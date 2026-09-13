"""decisions.md #67: title collisions the vault can produce and load_vault hides."""

from pathlib import Path

from learning_os.retrieval.loader import find_collisions, load_vault


def _write(root: Path, relative: str, body: str = "x") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def test_no_collisions_in_a_clean_vault(tmp_path: Path) -> None:
    _write(tmp_path, "TCP.md")
    _write(tmp_path, "UDP.md")
    assert find_collisions(tmp_path) == []


def test_exact_collision_across_directories(tmp_path: Path) -> None:
    _write(tmp_path, "validation data.md", "the real note")
    _write(tmp_path, "ML/validation data.md", "a scratch note")

    collisions = find_collisions(tmp_path)

    assert [c.tier for c in collisions] == ["exact"]
    assert len(collisions[0].paths) == 2


def test_exact_collision_is_invisible_to_load_vault(tmp_path: Path) -> None:
    """The reason this check reads the filesystem instead of the loaded dict."""
    _write(tmp_path, "validation data.md", "the real note")
    _write(tmp_path, "ML/validation data.md", "a scratch note")

    notes = load_vault(tmp_path)

    # Two files on disk, one note in the result: the collision has already
    # been swallowed by the time anything downstream can see it.
    assert len(list(tmp_path.rglob("*.md"))) == 2
    assert len(notes) == 1


def test_case_only_difference_is_an_exact_collision(tmp_path: Path) -> None:
    _write(tmp_path, "Kernel.md")
    _write(tmp_path, "sub/kernel.md")

    assert [c.tier for c in find_collisions(tmp_path)] == ["exact"]


def test_punctuation_tier_catches_spelling_variants(tmp_path: Path) -> None:
    _write(tmp_path, "Text Preprocessing.md")
    _write(tmp_path, "Text pre-processing.md")

    collisions = find_collisions(tmp_path)

    assert [c.tier for c in collisions] == ["punctuation"]
    assert {p.stem for p in collisions[0].paths} == {"Text Preprocessing", "Text pre-processing"}


def test_punctuation_tier_does_not_flag_genuinely_distinct_acronyms(tmp_path: Path) -> None:
    """HTTP/HTTPS and FTP/FTPS are different protocols, not duplicates."""
    for title in ("HTTP", "HTTPS", "FTP", "FTPS", "FLOP", "FLOPS"):
        _write(tmp_path, f"{title}.md")

    assert [c.tier for c in find_collisions(tmp_path)] == ["suffix"] * 3


def test_plus_and_hash_are_significant_not_punctuation(tmp_path: Path) -> None:
    """`C` / `C++` / `C#` and `HFS` / `HFS+` are distinct concepts."""
    for title in ("C", "C++", "C#", "HFS", "HFS+"):
        _write(tmp_path, f"{title}.md")

    assert find_collisions(tmp_path) == []


def test_a_file_is_reported_once_in_its_most_severe_tier(tmp_path: Path) -> None:
    """An exact pair must not reappear under punctuation or suffix."""
    _write(tmp_path, "Script.md")
    _write(tmp_path, "nested/script.md")
    _write(tmp_path, "scripting.md")

    collisions = find_collisions(tmp_path)
    reported = [path for collision in collisions for path in collision.paths]

    assert len(reported) == len(set(reported))
    assert [c.tier for c in collisions] == ["exact"]


def test_severity_order_is_stable(tmp_path: Path) -> None:
    _write(tmp_path, "a.md")
    _write(tmp_path, "deep/a.md")
    _write(tmp_path, "Home directory (~).md")
    _write(tmp_path, "home directory.md")

    assert [c.tier for c in find_collisions(tmp_path)] == ["exact", "punctuation"]


def test_dotted_directories_are_skipped(tmp_path: Path) -> None:
    """`.trash` holds deleted notes; they are not live duplicates."""
    _write(tmp_path, "TCP.md")
    _write(tmp_path, ".trash/TCP.md")

    assert find_collisions(tmp_path) == []
