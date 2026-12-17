"""decisions.md #70: load_vault's guard against two files sharing one title.

Auditing the vault for duplicates is the vault robots' job (`DUP-NAME`);
these tests only cover what this repo's own reader does when it meets one.
"""

import logging
from pathlib import Path

from learning_os.retrieval import loader
from learning_os.retrieval.loader import load_vault


def _write(root: Path, relative: str, body: str = "x") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def test_a_clean_vault_loads_every_note_without_warning(tmp_path: Path, caplog) -> None:
    _write(tmp_path, "TCP.md")
    _write(tmp_path, "UDP.md")

    with caplog.at_level(logging.WARNING, logger=loader.__name__):
        notes = load_vault(tmp_path)

    assert set(notes) == {"tcp", "udp"}
    assert caplog.records == []


def test_a_shared_title_is_logged(tmp_path: Path, caplog) -> None:
    _write(tmp_path, "validation data.md", "the real note")
    _write(tmp_path, "ML/validation data.md", "a scratch note")

    with caplog.at_level(logging.WARNING, logger=loader.__name__):
        notes = load_vault(tmp_path)

    assert len(notes) == 1
    assert len(caplog.records) == 1
    assert "validation data" in caplog.records[0].getMessage()


def test_case_only_difference_is_a_shared_title(tmp_path: Path, caplog) -> None:
    _write(tmp_path, "Kernel.md")
    _write(tmp_path, "sub/kernel.md")

    with caplog.at_level(logging.WARNING, logger=loader.__name__):
        notes = load_vault(tmp_path)

    assert list(notes) == ["kernel"]
    assert len(caplog.records) == 1


def test_the_winner_does_not_depend_on_walk_order(tmp_path: Path, monkeypatch) -> None:
    """Before #70 the last file walked silently won, so which note the tutor
    grounded on depended on the filesystem."""
    _write(tmp_path, "validation data.md", "the real note")
    _write(tmp_path, "ML/validation data.md", "a scratch note")
    walked = list(loader.iter_markdown_files(tmp_path))

    bodies = set()
    for order in (walked, list(reversed(walked))):
        monkeypatch.setattr(loader, "iter_markdown_files", lambda _path, order=order: iter(order))
        bodies.add(load_vault(tmp_path)["validation data"].body)

    assert len(bodies) == 1


def test_distinct_titles_that_only_look_alike_are_both_kept(tmp_path: Path, caplog) -> None:
    """Only an exact (case-insensitive) match shares a key; near-misses are
    the robots' call, not the loader's."""
    for title in ("HTTP", "HTTPS", "C", "C++", "Text Preprocessing", "Text pre-processing"):
        _write(tmp_path, f"{title}.md")

    with caplog.at_level(logging.WARNING, logger=loader.__name__):
        notes = load_vault(tmp_path)

    assert len(notes) == 6
    assert caplog.records == []


def test_dotted_directories_are_skipped(tmp_path: Path, caplog) -> None:
    """`.trash` holds deleted notes; they are not live duplicates."""
    _write(tmp_path, "TCP.md")
    _write(tmp_path, ".trash/TCP.md")

    with caplog.at_level(logging.WARNING, logger=loader.__name__):
        notes = load_vault(tmp_path)

    assert list(notes) == ["tcp"]
    assert caplog.records == []
