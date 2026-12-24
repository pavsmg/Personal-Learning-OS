"""decisions.md #95: a pattern's kind is a guess until the learner confirms it."""

import sqlite3

import pytest

from learning_os.mistakes import store
from learning_os.mistakes.service import list_patterns, record_pattern, update_pattern


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path / "test.db"


def test_a_tutors_kind_is_unconfirmed(db):
    pattern = record_pattern("english", "comparatives", "more weight to what you are capable of", kind="knowledge")
    assert (pattern.kind, pattern.kind_confirmed) == ("knowledge", False)


def test_the_learner_confirms_a_kind(db):
    record_pattern("english", "comparatives", "more weight to what you are capable of", kind="knowledge")
    pattern = update_pattern(
        "english", "comparatives", kind="habit", kind_confirmed=True,
        diagnosis="Learner confirmed: knows 'more' needs 'than'; a slip while speaking",
    )
    assert (pattern.kind, pattern.kind_confirmed) == ("habit", True)
    assert list_patterns("english")[0].kind_confirmed is True


def test_a_new_guess_unconfirms_it(db):
    record_pattern("english", "comparatives", "x", kind="habit")
    update_pattern("english", "comparatives", kind_confirmed=True)
    assert update_pattern("english", "comparatives", diagnosis="still a slip").kind_confirmed is True
    assert update_pattern("english", "comparatives", kind="transfer").kind_confirmed is False


def test_the_confirmation_is_exported(db):
    record_pattern("english", "comparatives", "x", kind="habit")
    update_pattern("english", "comparatives", kind_confirmed=True)
    import json

    from learning_os.mistakes import archive

    data = json.loads(archive.patterns_export_path(db).read_text())
    assert data["patterns"][0]["kind_confirmed"] is True


def test_existing_v8_database_gains_the_flag_unconfirmed(db):
    record_pattern("english", "comparatives", "x", kind="knowledge")
    conn = sqlite3.connect(db)
    conn.execute("ALTER TABLE patterns DROP COLUMN kind_confirmed")
    conn.execute("PRAGMA user_version = 8")
    conn.commit()
    conn.close()

    (pattern,) = store.query_patterns()
    assert (pattern.kind, pattern.kind_confirmed) == ("knowledge", False)
