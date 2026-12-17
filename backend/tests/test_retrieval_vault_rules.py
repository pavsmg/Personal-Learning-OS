"""decisions.md #69: reading the vault's own rules file instead of a mirror.

Hand-written fixtures only, like the rest of the retrieval tests.
"""

from pathlib import Path

from learning_os.retrieval.models import Note
from learning_os.retrieval.relations import NODE_TYPES, RELATIONS, RelationGraph
from learning_os.retrieval.vault_rules import DEFAULT_STATE_DIR, load_vault_rules


def _write_rules(vault: Path, text: str) -> None:
    (vault / ".claude").mkdir(parents=True, exist_ok=True)
    (vault / ".claude" / "vault.toml").write_text(text, encoding="utf-8")


def _note(title: str, frontmatter: dict) -> Note:
    return Note(
        title=title,
        path=Path(f"/vault/{title}.md"),
        frontmatter=frontmatter,
        tags=[],
        body="",
        outgoing_links=[],
    )


def test_no_rules_file_falls_back_to_built_in_defaults(tmp_path):
    rules = load_vault_rules(tmp_path)

    assert not rules.from_file
    assert rules.vocabulary.relations == RELATIONS
    assert rules.vocabulary.node_types == NODE_TYPES
    assert rules.state_dir == DEFAULT_STATE_DIR


def test_malformed_rules_file_falls_back_to_defaults(tmp_path):
    _write_rules(tmp_path, "[notes\nthis is not toml")

    rules = load_vault_rules(tmp_path)

    assert not rules.from_file
    assert rules.vocabulary.relations == RELATIONS


def test_rules_file_replaces_vocabulary_and_state_dir(tmp_path):
    _write_rules(
        tmp_path,
        '[vault]\nstate_dir = "robots/state"\n'
        '[notes]\ntypes = ["concept"]\nrelations = ["requires", "illustrates"]\n'
        'non_relation_keys = ["reviewed"]\n',
    )

    rules = load_vault_rules(tmp_path)

    assert rules.from_file
    assert rules.vocabulary.node_types == frozenset({"concept"})
    assert rules.vocabulary.relations == frozenset({"requires", "illustrates"})
    assert rules.state_dir == Path("robots/state")


def test_syllabus_dir_comes_from_rules_file_or_defaults(tmp_path):
    assert load_vault_rules(tmp_path).syllabus_dir == Path(".claude/syllabi")

    _write_rules(tmp_path, '[syllabus]\ndir = "robots/syllabi"\n')

    assert load_vault_rules(tmp_path).syllabus_dir == Path("robots/syllabi")


def test_built_in_metadata_keys_survive_a_vault_list_that_omits_them(tmp_path):
    """A vault that forgets to list `domain` must not turn `domain:` into an
    unknown relation on every note that carries one."""
    _write_rules(tmp_path, '[notes]\nnon_relation_keys = ["reviewed"]\n')

    keys = load_vault_rules(tmp_path).vocabulary.non_relation_keys

    assert {"reviewed", "domain", "type", "tags"} <= keys


def test_graph_built_with_vault_vocabulary_accepts_vault_metadata_keys(tmp_path):
    """The drift that motivated #69: `reviewed:` on a map was reported as an
    unknown relation because the mirrored list didn't know it."""
    _write_rules(tmp_path, '[notes]\nnon_relation_keys = ["reviewed", "level"]\n')
    vocabulary = load_vault_rules(tmp_path).vocabulary
    notes = {
        "german roadmap": _note("GERMAN ROADMAP", {"type": "moc", "reviewed": "2026-12-04", "level": "A1"}),
        "typo": _note("Typo", {"type": "concept", "requirez": "[[GERMAN ROADMAP]]"}),
    }

    graph = RelationGraph.from_notes(notes, vocabulary)

    assert graph.unknown_relations == {"typo": ["requirez"]}
