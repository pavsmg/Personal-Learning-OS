from learning_os.language.importer import import_all_languages, import_language_mistakes
from learning_os.mistakes import list_patterns, save_mistake
from learning_os.mistakes.pattern_import import import_patterns, parse_pattern_file
from learning_os.mistakes.service import get_learning_profile

MISTAKES_FIXTURE = """\
## Grammar

- **subject-verb agreement** (seen 2x) — said "he go" instead of "he goes". Status: Active
- **article omission** (seen 1x) — dropped "the". Status: Watching

## Vocabulary

- **false friend** (seen 3x) — confused two words. Status: Resolved
"""

LINUX_FIXTURE = """\
- **relative vs absolute paths** (seen 6x) — slips under load. Status: Watching (downgraded from Active — concept solid)
- **assuming flag meaning transfers** (seen 1x) — zip -f is not tar -f. Status: Active — recurring focus, not a one-off
"""


def set_env(monkeypatch, tmp_path, language_lab_root):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("LANGUAGE_LAB_PATH", str(language_lab_root))


def make_language_lab(tmp_path, language: str, mistakes_text: str | None = None):
    lang_dir = tmp_path / "language_lab" / "languages" / language
    lang_dir.mkdir(parents=True)
    if mistakes_text is not None:
        (lang_dir / "MISTAKES.md").write_text(mistakes_text, encoding="utf-8")
    return tmp_path / "language_lab"


def test_import_language_mistakes_creates_patterns_with_status_and_counts(tmp_path, monkeypatch):
    root = make_language_lab(tmp_path, "testlang", MISTAKES_FIXTURE)
    set_env(monkeypatch, tmp_path, root)

    assert import_language_mistakes("testlang") == 3

    patterns = {p.name: p for p in list_patterns(area="testlang")}
    assert patterns["subject-verb agreement"].status == "active"
    assert patterns["subject-verb agreement"].times_seen == 2
    assert patterns["article omission"].status == "watching"
    assert patterns["false friend"].status == "resolved"
    assert patterns["false friend"].times_seen == 3
    assert patterns["false friend"].source == "language-lab"
    assert get_learning_profile(domain="testlang") == []


def test_import_language_mistakes_is_idempotent(tmp_path, monkeypatch):
    root = make_language_lab(tmp_path, "testlang", MISTAKES_FIXTURE)
    set_env(monkeypatch, tmp_path, root)

    assert import_language_mistakes("testlang") == 3
    assert import_language_mistakes("testlang") == 0
    assert sum(p.times_seen for p in list_patterns()) == 6


def test_import_removes_the_old_fake_concept_rows(tmp_path, monkeypatch):
    root = make_language_lab(tmp_path, "testlang", MISTAKES_FIXTURE)
    set_env(monkeypatch, tmp_path, root)
    save_mistake("subject-verb agreement", "old import", "Grammar", "moderate", 0.7, "testlang")
    save_mistake("a real concept", "kept", "Grammar", "minor", 0.5, "testlang")

    import_language_mistakes("testlang")

    assert [m.concept for m in get_learning_profile(domain="testlang")] == ["a real concept"]


def test_import_language_mistakes_no_mistakes_file_returns_zero(tmp_path, monkeypatch):
    root = make_language_lab(tmp_path, "empty_lang")
    set_env(monkeypatch, tmp_path, root)

    assert import_language_mistakes("empty_lang") == 0


def test_import_all_languages_covers_every_language(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path, tmp_path / "missing")
    assert set(import_all_languages()) == {"chinese", "english", "german", "japanese", "turkish"}


def test_parse_keeps_the_remark_after_the_status_as_diagnosis(tmp_path, monkeypatch):
    entries = parse_pattern_file(LINUX_FIXTURE)

    assert [e["status"] for e in entries] == ["watching", "active"]
    assert entries[0]["remark"] == "downgraded from Active — concept solid"
    assert entries[1]["remark"] == "recurring focus, not a one-off"


def test_import_patterns_from_another_lab(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))

    assert len(import_patterns(LINUX_FIXTURE, "linux", "linux-practice-lab")) == 2

    paths = next(p for p in list_patterns("linux") if p.name.startswith("relative"))
    assert paths.times_seen == 6
    assert paths.diagnosis == "downgraded from Active — concept solid"
    assert paths.kind is None
