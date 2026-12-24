"""decisions.md #92, step 1: topics, their stage and their origin."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest
from fsrs import Rating

from learning_os.mistakes import Evidence, archive, get_learning_profile, save_mistake, store
from learning_os.mistakes.memory import MATURE_STABILITY_DAYS, replay_all, stage
from learning_os.sessions.service import create_session
from learning_os.topics import get_topic, list_topics, record_question

T0 = datetime(2026, 1, 1, 18, tzinfo=UTC)


def at(days: float) -> datetime:
    return T0 + timedelta(days=days)


def _on_time(ratings: list[Rating], first: Rating = Rating.Good) -> list:
    """Reviews each made on the day the previous card fell due."""
    reviews = [(T0, first)]
    for rating in ratings:
        reviews.append((replay_all(reviews)[-1].due, rating))
    return reviews


# --- the stage, from the FSRS history ---------------------------------------


def test_no_reviews_is_new():
    assert stage([]) == "new"


def test_a_first_session_only_starts_learning_even_when_easy():
    """A correct answer right after being taught proves little (#92 point 7)."""
    assert stage(replay_all([(T0, Rating.Easy)])) == "learning"


def test_on_time_successes_reach_review():
    cards = replay_all(_on_time([Rating.Good] * 4))
    assert cards[-1].stability >= MATURE_STABILITY_DAYS
    assert stage(cards) == "review"
    assert stage(cards[:2]) == "learning"


def test_a_lapse_after_review_is_relearning_until_mature_again():
    reviews = _on_time([Rating.Good] * 4)
    lapsed = reviews + [(replay_all(reviews)[-1].due, Rating.Again)]
    assert stage(replay_all(lapsed)) == "relearning"
    recovering = lapsed + [(replay_all(lapsed)[-1].due, Rating.Good)]
    assert stage(replay_all(recovering)) == "relearning"
    while replay_all(recovering)[-1].stability < MATURE_STABILITY_DAYS:
        recovering.append((replay_all(recovering)[-1].due, Rating.Good))
    assert stage(replay_all(recovering)) == "review"


def test_a_miss_while_learning_stays_learning():
    assert stage(replay_all([(at(0), Rating.Good), (at(2), Rating.Again)])) == "learning"


# --- topics -----------------------------------------------------------------


@pytest.fixture
def vault(tmp_path, monkeypatch):
    (tmp_path / "Vim.md").write_text("---\ndomain: linux\n---\nA modal text editor.\n", encoding="utf-8")
    (tmp_path / "Hub.md").write_text("---\ndomain: chemistry\n---\nlinks [[Vim]] and [[Bonds]].\n", encoding="utf-8")
    (tmp_path / "Bonds.md").write_text("chemical bonds\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path


def _evidence(concept: str, domain: str, outcome: str, days_ago: float) -> None:
    store.insert_evidence(
        Evidence(
            domain=domain,
            concept=concept,
            timestamp=datetime.now(UTC) - timedelta(days=days_ago),
            outcome=outcome,
            quality=0.9,
            source="session_grading",
            session_id=f"s-{concept}-{domain}-{days_ago}",
        )
    )


def test_a_vault_note_never_tested_or_asked_is_new_from_the_vault(vault):
    topic = get_topic("vim")
    assert (topic.title, topic.in_vault, topic.origins, topic.stage) == ("Vim", True, ["vault"], "new")
    assert topic.recall_now is None


def test_an_unknown_title_is_new_with_no_origin(vault):
    topic = get_topic("Parliament vs congress")
    assert (topic.in_vault, topic.origins, topic.stage, topic.times_asked) == (False, [], "new", 0)


def test_record_question_uses_the_notes_spelling_and_adds_the_asked_origin(vault):
    record_question("vim", "What does D do?", domain="linux", session_id="s-1")
    topic = record_question("VIM", "How do I quit?")

    assert topic.title == "Vim"
    assert topic.origins == ["vault", "asked"]
    assert topic.times_asked == 2
    assert topic.recent_questions == ["How do I quit?", "What does D do?"]
    assert topic.domains == ["linux"]
    assert topic.stage == "new"


def test_a_question_without_a_note_is_asked_only(vault):
    topic = record_question("Reverse tunnel", "What is a reverse tunnel?")
    assert (topic.in_vault, topic.origins, topic.stage) == (False, ["asked"], "new")


def test_a_tested_topic_has_a_stage_and_its_memory_model(vault):
    _evidence("Vim", "linux", "correct", days_ago=1)
    topic = get_topic("Vim")
    assert topic.stage == "learning"
    assert topic.conceptual_understanding == 1.0
    assert 0 < topic.recall_now <= 1
    assert get_learning_profile("linux")[0].stage == "learning"


def test_one_topic_across_domains(vault):
    _evidence("Bonds", "chemistry", "correct", days_ago=3)
    save_mistake("bonds", "x", "conceptual", "minor", 0.9, "physics")
    topic = get_topic("Bonds")
    assert sorted(topic.domains) == ["chemistry", "physics"]
    assert topic.observation_count == 2


def test_list_topics_filters_and_orders_by_recent_activity(vault):
    _evidence("Bonds", "chemistry", "correct", days_ago=10)
    record_question("Reverse tunnel", "What is it?")
    record_question("Vim", "What does D do?")

    assert [t.title for t in list_topics()] == ["Vim", "Reverse tunnel", "Bonds"]
    assert [t.title for t in list_topics(stage="new", origin="asked")] == ["Vim", "Reverse tunnel"]
    assert [t.title for t in list_topics(origin="vault")] == ["Vim", "Bonds"]
    assert [t.title for t in list_topics(stage="learning")] == ["Bonds"]


def test_the_session_plan_gives_each_concept_its_stage(vault):
    _evidence("Bonds", "chemistry", "correct", days_ago=1)
    plan = create_session("Hub", max_concepts=3)
    assert set(plan.concepts) == {"Hub", "Vim", "Bonds"}
    assert plan.stages == {"Hub": "new", "Vim": "new", "Bonds": "learning"}


def test_questions_are_exported(vault):
    record_question("Vim", "What does D do?", session_id="s-1")
    data = json.loads(archive.questions_export_path(vault / "test.db").read_text())
    assert data[0]["topic"] == "Vim"
    assert data[0]["session_id"] == "s-1"


def test_existing_v4_database_gains_the_questions_table(vault):
    store._connect().close()
    conn = sqlite3.connect(vault / "test.db")
    conn.execute("DROP TABLE questions")
    conn.execute("PRAGMA user_version = 4")
    conn.commit()
    conn.close()

    assert record_question("Vim", "What does D do?").times_asked == 1


def test_long_questions_are_cut(vault):
    topic = record_question("Vim", "word " * 200)
    assert topic.recent_questions[0].endswith("…")
