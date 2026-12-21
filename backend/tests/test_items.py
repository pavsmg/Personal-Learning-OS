"""decisions.md #92, step 2: items, the exact facts under a topic."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from learning_os.mistakes import archive, list_patterns, store
from learning_os.mistakes.pattern_memory import NEW_APPROACH_LAPSES
from learning_os.tools_interface import TOOLS
from learning_os.topics import add_item, get_topic, list_items, list_topics, review_item


@pytest.fixture
def vault(tmp_path, monkeypatch):
    (tmp_path / "VIM.md").write_text("A modal text editor.\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path


def _age_reviews(days: float) -> None:
    """Moves every recorded review `days` into the past."""
    with store._connect() as conn:
        for row in conn.execute("SELECT id, timestamp FROM item_reviews").fetchall():
            moved = datetime.fromisoformat(row["timestamp"]) - timedelta(days=days)
            conn.execute("UPDATE item_reviews SET timestamp = ? WHERE id = ?", (moved.isoformat(), row["id"]))


D = ("delete from the cursor to the end of the line", "D")


def test_add_item_needs_the_learners_yes(vault):
    with pytest.raises(ValueError, match="Ask the learner"):
        add_item("vim", *D, confirmed_by_learner=False)
    assert list_items() == []


def test_a_new_item_from_a_question_is_learning_and_due_tomorrow(vault):
    item = add_item("vim", *D, confirmed_by_learner=True, domain="linux", session_id="s-1")

    assert (item.topic, item.cue, item.answer) == ("VIM", D[0], "D")
    assert item.stage == "learning"
    assert item.times_asked == 1
    assert not item.due
    assert timedelta(hours=12) < item.next_review - item.created_at <= timedelta(days=2)


@pytest.mark.parametrize(
    "cue,answer",
    [
        ("delete to end of line", "d$"),  # cue inside the other
        ("vim: what deletes until the line ends?", "D"),  # same answer
        ("delete cursor end line", "C"),  # most words shared
    ],
)
def test_near_duplicates_are_refused_and_named(vault, cue, answer):
    add_item("vim", *D, confirmed_by_learner=True)
    with pytest.raises(ValueError, match="already has a similar item"):
        add_item("VIM", cue, answer, confirmed_by_learner=True)


def test_a_confirmed_distinct_item_is_added(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    add_item("vim", "change to the end of the line", "C", confirmed_by_learner=True, distinct_from_similar=True)
    assert [i.answer for i in list_items("vim")] == ["D", "C"]


def test_a_different_fact_is_not_a_duplicate(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    add_item("vim", "undo the last change", "u", confirmed_by_learner=True)
    assert len(list_items("vim")) == 2


def test_recalling_on_time_grows_the_gap(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    _age_reviews(1)
    first = review_item("vim", D[0], "recalled")
    _age_reviews(first.stability_days)
    second = review_item("vim", D[0], "recalled")
    assert second.stability_days > first.stability_days
    assert second.times_asked == 1


def test_asking_again_after_learning_it_is_a_lapse(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    _age_reviews(1)
    review_item("vim", D[0], "recalled")
    _age_reviews(3)
    item = review_item("vim", D[0], "asked")
    assert (item.times_asked, item.lapses) == (2, 1)


def test_repeated_lapses_ask_for_a_new_approach(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    for _ in range(NEW_APPROACH_LAPSES):
        _age_reviews(2)
        review_item("vim", D[0], "recalled")
        _age_reviews(2)
        item = review_item("vim", D[0], "missed")
    assert item.lapses == NEW_APPROACH_LAPSES
    assert item.needs_new_approach


def test_review_of_an_unknown_item_lists_the_topics_items(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    with pytest.raises(ValueError, match="delete from the cursor"):
        review_item("vim", "quit without saving", "asked")


def test_a_miss_can_also_be_a_pattern_occurrence(vault):
    add_item("vim", *D, confirmed_by_learner=True, domain="linux")
    review_item("vim", D[0], "missed", pattern="confuses D and dd")
    [pattern] = list_patterns("linux")
    assert pattern.name == "confuses D and dd"
    assert pattern.recent_examples[0].startswith(D[0])


def test_due_only_lists_the_most_overdue_first(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    _age_reviews(5)
    add_item("vim", "undo the last change", "u", confirmed_by_learner=True)
    _age_reviews(2)
    add_item("vim", "redo", "Ctrl-r", confirmed_by_learner=True)

    assert [i.answer for i in list_items(due_only=True)] == ["D", "u"]


def test_topics_count_their_items(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    _age_reviews(3)
    add_item("Tar", "give the archive's file name", "-f", confirmed_by_learner=True)

    assert (get_topic("vim").items, get_topic("vim").items_due) == (1, 1)
    assert [t.title for t in list_topics()] == ["Tar", "VIM"]  # a topic with only items is listed too


def test_items_are_exported(vault):
    add_item("vim", *D, confirmed_by_learner=True)
    data = json.loads(archive.items_export_path(vault / "test.db").read_text())
    assert data["items"][0]["answer"] == "D"
    assert data["reviews"][0]["outcome"] == "asked"


def test_existing_v5_database_gains_the_item_tables(vault):
    store._connect().close()
    conn = sqlite3.connect(vault / "test.db")
    conn.execute("DROP TABLE item_reviews")
    conn.execute("DROP TABLE items")
    conn.execute("PRAGMA user_version = 5")
    conn.commit()
    conn.close()

    assert add_item("vim", *D, confirmed_by_learner=True).answer == "D"


def test_add_item_schema_says_to_ask_first():
    properties = TOOLS["add_item"].parameters_schema["properties"]
    assert "confirmed_by_learner" in TOOLS["add_item"].parameters_schema["required"]
    assert {"distinct_from_similar", "first_outcome"} <= set(properties)
