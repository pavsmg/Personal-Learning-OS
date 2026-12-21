"""decisions.md #92, step 3: fields, tiers, the queue and per-session limits."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from learning_os.mistakes import Evidence, archive, recommend_domain, store
from learning_os.sessions.service import _limit_new_concepts, create_session
from learning_os.topics import (
    add_item,
    get_topic,
    list_priorities,
    record_question,
    set_priority,
    set_session_limits,
    study_queue,
)


@pytest.fixture
def vault(tmp_path, monkeypatch):
    notes = {
        "Linux Kernel.md": "---\ndomain: linux\n---\nthe kernel map, [[Scheduler]]\n",
        "Scheduler.md": "---\ndomain: linux\n---\nthe process scheduler\n",
        "Grep.md": "---\ndomain: linux\n---\nsearch text\n",
        "Parliament.md": "---\ndomain: politics\n---\na legislature\n",
        "VIM.md": "a modal text editor\n",
    }
    for name, text in notes.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    health = tmp_path / ".claude" / "health"
    health.mkdir(parents=True)
    (health / "maps.json").write_text(
        json.dumps(
            {
                "expected_domain": {
                    "Scheduler.md": {"domain": "linux", "home": "Linux Kernel.md", "certain": True},
                    "Grep.md": {"domain": "linux", "home": "Text tools.md", "certain": True},
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path


def _evidence(concept, domain, days_ago, outcome="correct"):
    store.insert_evidence(
        Evidence(
            domain=domain,
            concept=concept,
            timestamp=datetime.now(UTC) - timedelta(days=days_ago),
            outcome=outcome,
            quality=0.9,
            source="session_grading",
            session_id=f"s-{concept}-{days_ago}",
        )
    )


# --- fields and tiers -------------------------------------------------------


def test_fields_are_the_notes_domain_and_home_map(vault):
    assert get_topic("Scheduler").fields == ["linux", "Linux Kernel"]
    assert get_topic("Scheduler").tier == "normal"


def test_a_topic_with_no_field_is_unfiled(vault):
    assert get_topic("VIM").fields == []
    assert get_topic("VIM").tier == "unfiled"
    assert record_question("Committee", "What's a committee?").tier == "unfiled"


def test_set_priority_takes_domains_maps_and_topics(vault):
    set_priority("LINUX", "priority")
    set_priority("linux kernel", "ignore")
    set_priority("vim", "priority")

    assert list_priorities().tiers == {"linux": "priority", "Linux Kernel": "ignore", "VIM": "priority"}
    assert get_topic("Grep").tier == "priority"  # from its domain
    assert get_topic("Scheduler").tier == "ignore"  # its map wins over its domain
    assert get_topic("VIM").tier == "priority"  # a topic's own tier


def test_normal_removes_the_tier(vault):
    set_priority("linux", "priority")
    set_priority("linux", "normal")
    assert list_priorities().tiers == {}


def test_an_unknown_field_is_refused_with_the_closest(vault):
    with pytest.raises(ValueError, match="Closest: linux"):
        set_priority("linx", "priority")


def test_an_asked_topic_can_get_a_tier(vault):
    record_question("Committee", "What's a committee?")
    set_priority("committee", "priority")
    assert get_topic("Committee").tier == "priority"


def test_list_priorities_names_the_vault_fields(vault):
    priorities = list_priorities()
    assert "linux" in priorities.domains and "politics" in priorities.domains
    assert priorities.maps == ["Linux Kernel", "Text tools"]
    assert (priorities.new_topics_per_session, priorities.new_items_per_session) == (2, 5)


def test_session_limits_change_and_are_checked(vault):
    assert set_session_limits(new_topics_per_session=4).new_topics_per_session == 4
    assert list_priorities().new_items_per_session == 5
    with pytest.raises(ValueError):
        set_session_limits(new_items_per_session=-1)


# --- the queue --------------------------------------------------------------


def test_due_topics_priority_first_ignored_left_out(vault):
    _evidence("Parliament", "politics", days_ago=30)
    _evidence("Grep", "linux", days_ago=10)
    _evidence("Scheduler", "linux", days_ago=40)
    set_priority("Text tools", "priority")
    set_priority("Linux Kernel", "ignore")

    queue = study_queue()

    assert [t.title for t in queue.due_topics] == ["Grep", "Parliament"]


def test_new_topics_are_the_asked_ones_up_to_the_limit(vault):
    for title in ("Grep", "Parliament", "Scheduler"):
        record_question(title, f"What is {title}?")
    record_question("Grep", "How does grep -v work?")
    set_priority("linux", "priority")

    queue = study_queue()

    assert [t.title for t in queue.new_topics] == ["Grep", "Scheduler"]  # limit 2, priority first


def test_off_interest_questions_are_recorded_quietly_and_suggested_when_they_recur(vault):
    set_priority("politics", "ignore")
    for _ in range(3):
        record_question("Parliament", "What's the difference between parliament and congress?")
    record_question("Committee", "What's a committee?")

    queue = study_queue()

    assert queue.new_topics == []
    assert [t.title for t in queue.suggestions] == ["Parliament"]
    assert get_topic("Parliament").times_asked == 3


def test_due_items_follow_their_topics_tier(vault):
    set_priority("vim", "priority")
    add_item("vim", "delete to the end of the line", "D", confirmed_by_learner=True)
    add_item("Parliament", "the lower house of the UK", "House of Commons", confirmed_by_learner=True,
             domain="politics")
    set_priority("politics", "ignore")
    with store._connect() as conn:
        conn.execute("UPDATE item_reviews SET timestamp = ?", ((datetime.now(UTC) - timedelta(days=5)).isoformat(),))

    assert [i.answer for i in study_queue().due_items] == ["D"]


def test_add_item_respects_the_new_items_limit_per_session(vault):
    set_session_limits(new_items_per_session=1)
    add_item("vim", "delete to the end of the line", "D", confirmed_by_learner=True, session_id="s-1")
    with pytest.raises(ValueError, match="limit"):
        add_item("vim", "undo", "u", confirmed_by_learner=True, session_id="s-1")
    add_item("vim", "undo", "u", confirmed_by_learner=True, session_id="s-2")


# --- the planner --------------------------------------------------------------


def test_an_automatic_session_starts_from_a_priority_topic(vault):
    _evidence("Parliament", "politics", days_ago=60)
    _evidence("Grep", "linux", days_ago=10)
    set_priority("linux", "priority")

    assert create_session().concepts[0] == "Grep"


def test_an_automatic_session_skips_ignored_domains(vault):
    _evidence("Parliament", "politics", days_ago=60)
    _evidence("Grep", "linux", days_ago=1)
    assert recommend_domain() == "politics"
    set_priority("politics", "ignore")

    assert recommend_domain(exclude={"politics"}) == "linux"
    assert create_session().concepts[0] == "Grep"


def test_a_plan_keeps_at_most_the_limit_of_new_concepts(vault):
    memories = {"tracked": object()}
    assert _limit_new_concepts(["Anchor", "a", "tracked", "b", "c"], memories) == ["Anchor", "a", "tracked"]
    set_session_limits(new_topics_per_session=0)
    assert _limit_new_concepts(["Anchor", "a", "tracked"], memories) == ["Anchor", "tracked"]


# --- storage -----------------------------------------------------------------


def test_priorities_and_settings_are_exported(vault):
    set_priority("linux", "priority")
    set_session_limits(new_items_per_session=3)
    data = json.loads(archive.settings_export_path(vault / "test.db").read_text())
    assert data == {"priorities": {"linux": "priority"}, "study_settings": {"new_items_per_session": 3}}


def test_existing_v6_database_gains_the_settings_tables(vault):
    store._connect().close()
    conn = sqlite3.connect(vault / "test.db")
    conn.execute("DROP TABLE priorities")
    conn.execute("DROP TABLE study_settings")
    conn.execute("PRAGMA user_version = 6")
    conn.commit()
    conn.close()

    assert set_priority("linux", "priority").tiers == {"linux": "priority"}
