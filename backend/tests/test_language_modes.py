"""decisions.md #93: language practice, speaking and grammar dissection."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from learning_os.language import LANGUAGES
from learning_os.mistakes import store
from learning_os.topics import add_item, get_topic, list_items, record_question
from learning_os.topics.items import _form


@pytest.fixture
def vault(tmp_path, monkeypatch):
    (tmp_path / "Note.md").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path


def test_mandarin_is_a_language():
    assert "chinese" in LANGUAGES


def test_items_default_to_production(vault):
    item = add_item("vim", "delete to the end of the line", "D", confirmed_by_learner=True)
    assert (item.direction, item.context) == ("production", "")


def test_a_word_keeps_its_direction_and_sentence(vault):
    item = add_item(
        "Japanese vocabulary",
        "通学",
        "commuting to school",
        confirmed_by_learner=True,
        direction="recognition",
        context="毎日電車で通学しています。",
        domain="japanese",
    )
    assert (item.direction, item.context) == ("recognition", "毎日電車で通学しています。")


def test_a_words_two_directions_are_not_duplicates(vault):
    add_item("Japanese vocabulary", "通学", "commuting to school", confirmed_by_learner=True,
             direction="recognition")
    add_item("Japanese vocabulary", "commuting to school, in Japanese", "通学 (つうがく)",
             confirmed_by_learner=True)
    with pytest.raises(ValueError, match="similar"):
        add_item("Japanese vocabulary", "通学 meaning", "going to school", confirmed_by_learner=True,
                 direction="recognition")
    assert len(list_items("Japanese vocabulary")) == 2


def _age_into_review(cue):
    """Rewrite one item's history into three recalls weeks apart."""
    with store._connect() as conn:
        (item_id,) = conn.execute("SELECT id FROM items WHERE cue = ?", (cue,)).fetchone()
        conn.execute("DELETE FROM item_reviews WHERE item_id = ?", (item_id,))
        now = datetime.now(UTC)
        for days in (200, 120, 40):
            conn.execute(
                "INSERT INTO item_reviews (item_id, timestamp, outcome, source) VALUES (?, ?, 'recalled', 'test')",
                (item_id, (now - timedelta(days=days)).isoformat()),
            )


def test_a_solid_recognition_item_offers_production(vault):
    add_item("Japanese vocabulary", "通学", "commuting to school", confirmed_by_learner=True,
             direction="recognition")
    assert list_items()[0].offer_production is False  # not solid yet
    _age_into_review("通学")
    item = list_items()[0]
    assert item.stage == "review"
    assert item.offer_production is True

    add_item("Japanese vocabulary", "commuting to school, in Japanese", "通学 (つうがく)",
             confirmed_by_learner=True)
    assert [i.offer_production for i in list_items()] == [False, False]


def test_form_ignores_readings_and_backticks():
    assert _form("通学 (つうがく)") == _form("通学（つうがく）") == "通学"
    assert _form("`D`") == "d"


def test_a_forgotten_topic_counts_as_a_failed_recall(vault):
    record_question("Japanese: kureru vs morau", "What's the difference between kureru and morau?",
                    domain="japanese")
    assert get_topic("Japanese: kureru vs morau").stage == "new"

    topic = record_question("Japanese: kureru vs morau", "Remind me the difference", domain="japanese",
                            forgotten=True)

    assert topic.stage == "learning"
    assert topic.times_asked == 2
    (row,) = store.query_evidence(domain="japanese")
    assert (row.outcome, row.source) == ("incorrect", "learner_forgot")


def test_two_forgets_in_a_row_both_count(vault):
    record_question("Japanese: で vs に", "Remind me", domain="japanese", forgotten=True)
    record_question("Japanese: で vs に", "Remind me again", domain="japanese", forgotten=True)
    assert get_topic("Japanese: で vs に").observation_count == 2


def test_existing_v7_database_gains_direction_and_context(vault):
    store._connect().close()
    conn = sqlite3.connect(vault / "test.db")
    conn.execute("DROP TABLE item_reviews")
    conn.execute("DROP TABLE items")
    conn.execute(
        "CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, cue TEXT NOT NULL, "
        "answer TEXT NOT NULL, domain TEXT, source TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO items (topic, cue, answer, source, created_at) VALUES ('VIM', 'undo', 'u', 'x', ?)",
        (datetime.now(UTC).isoformat(),),
    )
    conn.execute("PRAGMA user_version = 7")
    conn.commit()
    conn.close()

    (item,) = store.query_items()
    assert (item.direction, item.context) == ("production", "")
