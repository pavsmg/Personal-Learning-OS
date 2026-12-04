"""decisions.md #69: reading the vault's knowledge tree from the file its
robots generate, rather than re-deriving the tree here."""

import json
from pathlib import Path

from learning_os.retrieval.tree import get_knowledge_tree


def _write_maps(vault: Path, expected_domain: dict, state_dir: str = ".claude/health") -> None:
    directory = vault / state_dir
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "maps.json").write_text(json.dumps({"expected_domain": expected_domain}), encoding="utf-8")


def test_missing_tree_file_gives_no_domain(tmp_path):
    tree = get_knowledge_tree(tmp_path)

    assert tree.domain_for(tmp_path / "TCP.md", tmp_path) is None


def test_domain_is_found_by_vault_relative_path(tmp_path):
    _write_maps(
        tmp_path,
        {"Artificial Intelligence/CNN.md": {"domain": "deep-learning", "home": "Deep Learning MOC.md", "certain": True}},
    )

    found = get_knowledge_tree(tmp_path).domain_for(tmp_path / "Artificial Intelligence" / "CNN.md", tmp_path)

    assert found is not None
    assert (found.domain, found.home, found.certain) == ("deep-learning", "Deep Learning MOC.md", True)


def test_title_fallback_finds_a_note_that_moved_folders(tmp_path):
    _write_maps(tmp_path, {"Old Folder/Tokenization.md": {"domain": "nlp", "home": "NLP MOC.md", "certain": False}})

    found = get_knowledge_tree(tmp_path).domain_for(tmp_path / "Tokenization.md", tmp_path)

    assert found is not None and found.domain == "nlp"


def test_title_shared_by_two_notes_is_not_guessed(tmp_path):
    _write_maps(
        tmp_path,
        {
            "Physics/Entropy.md": {"domain": "physics", "home": "PHYSICS ROADMAP.md", "certain": True},
            "Maths/Entropy.md": {"domain": "math-foundations", "home": "Math Foundations MOC.md", "certain": True},
        },
    )

    assert get_knowledge_tree(tmp_path).domain_for(tmp_path / "Entropy.md", tmp_path) is None


def test_state_dir_comes_from_the_vault_rules_file(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "vault.toml").write_text('[vault]\nstate_dir = "robots"\n', encoding="utf-8")
    _write_maps(tmp_path, {"TCP.md": {"domain": "networking", "home": "Networking.md", "certain": True}}, "robots")

    found = get_knowledge_tree(tmp_path).domain_for(tmp_path / "TCP.md", tmp_path)

    assert found is not None and found.domain == "networking"
