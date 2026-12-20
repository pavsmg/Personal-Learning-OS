"""decisions.md #81: error patterns, stored next to mistakes."""

import json
import sqlite3

import pytest

from learning_os.mistakes import (
    get_learning_profile,
    list_patterns,
    record_pattern,
    save_mistake,
    update_pattern,
)
from learning_os.mistakes import archive, store
from learning_os.tools_interface import TOOLS


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path / "test.db"


def test_record_pattern_creates_then_counts_occurrences(db):
    record_pattern("linux", "tar -f placement", "typed tar -cfz a.tar", correction="tar -czf a.tar")
    pattern = record_pattern("Linux", "TAR -F placement", "typed tar -c -f -z x.tar.gz")

    assert pattern.times_seen == 2
    assert pattern.status == "active"
    assert pattern.kind is None
    assert pattern.recent_examples[0] == "typed tar -c -f -z x.tar.gz"
    assert len(list_patterns()) == 1


def test_kind_fills_once_and_update_pattern_changes_it(db):
    record_pattern("linux", "relative paths", "2>dev/null", kind="knowledge")
    record_pattern("linux", "relative paths", "cd'd wrong", kind="habit")
    assert list_patterns("linux")[0].kind == "knowledge"

    updated = update_pattern("linux", "relative paths", kind="habit", diagnosis="4/4 on a drill; slips under load")

    assert updated.kind == "habit"
    assert updated.diagnosis.startswith("4/4")


def test_update_pattern_merges_related_concepts(db):
    record_pattern("linux", "p", "x", related_concepts=["find"])
    updated = update_pattern("linux", "p", related_concepts=["FIND", "Command flags"])
    assert updated.related_concepts == ["find", "Command flags"]


def test_update_unknown_pattern_raises(db):
    with pytest.raises(ValueError):
        update_pattern("linux", "nope", status="resolved")


def test_new_occurrence_reactivates_a_resolved_pattern(db):
    record_pattern("english", "a/an", "an conversational agent")
    update_pattern("english", "a/an", status="resolved")
    assert list_patterns(status="resolved")

    assert record_pattern("english", "a/an", "an university").status == "active"


def test_new_occurrence_reactivates_a_watching_pattern(db):
    """decisions.md #89: watching means "looks fixed, keep an eye on it", so a
    recurrence sends it back to active instead of leaving it on watch."""
    record_pattern("english", "hesitation", "restarts when explaining")
    update_pattern("english", "hesitation", status="watching")

    assert record_pattern("english", "hesitation", "restarts again").status == "active"


def test_save_mistake_with_a_pattern_reactivates_it_too(db):
    record_pattern("linux", "flag order", "ls file -l")
    update_pattern("linux", "flag order", status="watching")

    save_mistake("ls", "Put the flag after the file.", "procedural", "minor", 0.5, "linux", pattern="flag order")

    assert list_patterns(area="linux")[0].status == "active"


def test_importer_status_wins_over_its_own_occurrences(db, tmp_path):
    """The importer records occurrences first and sets the file's status last,
    so an imported Watching pattern stays watching."""
    from learning_os.mistakes.pattern_import import import_patterns

    import_patterns("- **a/an** (seen 2x) — an university. Status: Watching\n", area="english", source="lab")

    assert list_patterns(area="english")[0].status == "watching"


def test_list_patterns_filters_by_area_and_status(db):
    record_pattern("linux", "p1", "x")
    record_pattern("python", "p2", "y")
    update_pattern("python", "p2", status="watching")

    assert [p.name for p in list_patterns(area="python")] == ["p2"]
    assert [p.name for p in list_patterns(status="active")] == ["p1"]


def test_invalid_kind_is_rejected(db):
    record_pattern("linux", "p", "x")
    with pytest.raises(sqlite3.IntegrityError):
        update_pattern("linux", "p", kind="laziness")


def test_save_mistake_with_pattern_links_the_occurrence(db):
    save_mistake(
        concept="find",
        explanation="used -size 5MB",
        category="syntax",
        severity="minor",
        confidence=0.8,
        domain="linux",
        pattern="find -size suffix",
    )

    [pattern] = list_patterns("linux")
    assert pattern.times_seen == 1
    assert pattern.related_concepts == ["find"]
    [occurrence] = store.query_occurrences()
    assert occurrence.mistake_id is not None
    assert occurrence.session_id is None


def test_save_mistake_passes_the_session_to_the_occurrence(db):
    save_mistake("find", "x", "syntax", "minor", 0.5, "linux", pattern="p", session_id="s-1")

    [occurrence] = store.query_occurrences()
    assert occurrence.session_id == "s-1"
    assert len(get_learning_profile(domain="linux")) == 1


def test_save_mistake_without_pattern_records_none(db):
    save_mistake("find", "x", "syntax", "minor", 0.5, "linux")
    assert list_patterns() == []


def test_patterns_export_holds_patterns_and_occurrences(db):
    record_pattern("linux", "p", "first", correction="fix")
    data = json.loads(archive.patterns_export_path(db).read_text())

    assert data["patterns"][0]["name"] == "p"
    assert "times_seen" not in data["patterns"][0]
    assert data["occurrences"][0]["example"] == "first"


def test_existing_v2_database_gains_the_pattern_tables(db):
    store._connect().close()
    conn = sqlite3.connect(db)
    conn.execute("DROP TABLE pattern_occurrences")
    conn.execute("DROP TABLE patterns")
    conn.execute("PRAGMA user_version = 2")
    conn.commit()
    conn.close()

    record_pattern("linux", "p", "x")
    assert len(list_patterns()) == 1


def test_delete_mistakes_removes_only_matching_rows(db):
    save_mistake("Subject-Verb Agreement", "x", "grammar", "minor", 0.5, "english")
    save_mistake("keep me", "x", "grammar", "minor", 0.5, "english")
    save_mistake("subject-verb agreement", "x", "grammar", "minor", 0.5, "german")

    assert store.delete_mistakes("english", ["subject-verb agreement"]) == 1
    assert {m.concept for m in get_learning_profile(domain="english")} == {"keep me"}
    assert len(get_learning_profile(domain="german")) == 1


def test_pattern_tools_hide_internal_parameters():
    assert "_mistake_id" not in TOOLS["record_pattern"].parameters_schema["properties"]
    assert "pattern" in TOOLS["save_mistake"].parameters_schema["properties"]



# decisions.md #85: the explanation limit is stated to the agent and cuts
# at a word boundary.


def test_shorten_cuts_at_a_word_boundary_with_an_ellipsis():
    from learning_os.mistakes.service import MAX_EXPLANATION_CHARS, shorten

    text = "word " * 100
    short = shorten(text)
    assert len(short) <= MAX_EXPLANATION_CHARS
    assert short.endswith("word…")
    assert shorten("fits") == "fits"


def test_save_mistake_schema_states_the_limit():
    from learning_os.mistakes.service import MAX_EXPLANATION_CHARS

    for tool, field in (("save_mistake", "explanation"), ("record_pattern", "example"), ("record_pattern", "correction")):
        description = TOOLS[tool].parameters_schema["properties"][field]["description"]
        assert str(MAX_EXPLANATION_CHARS) in description


def test_mcp_accepts_text_over_the_limit_and_cuts_it(db):
    import asyncio

    from learning_os.mcp_server.server import build_server

    asyncio.run(
        build_server().call_tool(
            "save_mistake",
            {"concept": "c", "explanation": "long " * 200, "category": "x", "severity": "minor",
             "confidence": 0.5, "domain": "linux"},
        )
    )
    [entry] = store.query_mistakes()
    assert entry.explanation.endswith("long…")
