"""decisions.md #69: the vault's own rules file, read instead of copied.

The vault keeps the values its maintenance robots enforce in
`<vault>/.claude/vault.toml`: the note types, the relation vocabulary, the
frontmatter keys that are metadata rather than relations, where its
generated state lives, and where its syllabi live (#72). This project used to mirror those lists in code,
and the mirror drifted (it didn't know `reviewed:`, which the vault puts
on every rebuilt map). Reading the file makes the vault the single source.

Every value falls back to this project's built-in default when the file
or a key is missing, so test fixtures and a vault without the file behave
exactly as before.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from learning_os.retrieval.relations import (
    ANNOTATABLE,
    NODE_TYPES,
    NON_RELATION_KEYS,
    RELATIONS,
    SYMMETRIC,
    Vocabulary,
)

CONFIG_RELATIVE_PATH = Path(".claude") / "vault.toml"
DEFAULT_STATE_DIR = Path(".claude") / "health"
DEFAULT_SYLLABUS_DIR = Path(".claude") / "syllabi"


@dataclass(frozen=True)
class VaultRules:
    vocabulary: Vocabulary = field(default_factory=Vocabulary)
    state_dir: Path = DEFAULT_STATE_DIR
    syllabus_dir: Path = DEFAULT_SYLLABUS_DIR
    #: True when the values came from the vault's file rather than defaults.
    from_file: bool = False


def _path(section: dict, key: str, default: Path) -> Path:
    value = section.get(key)
    return Path(value) if isinstance(value, str) and value else default


def _set(section: dict, key: str, default: frozenset[str]) -> frozenset[str]:
    value = section.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return default
    return frozenset(value)


def load_vault_rules(vault_path: Path) -> VaultRules:
    """Read `<vault_path>/.claude/vault.toml`, falling back to defaults.

    `non_relation_keys` is the union of the vault's list and the built-in
    one: a vault that forgets to list `domain` must not turn `domain:`
    into an "unknown relation" for every note that carries it.
    """
    path = vault_path / CONFIG_RELATIVE_PATH
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return VaultRules()

    notes = data.get("notes") if isinstance(data.get("notes"), dict) else {}
    vocabulary = Vocabulary(
        node_types=_set(notes, "types", NODE_TYPES),
        relations=_set(notes, "relations", RELATIONS),
        annotatable=_set(notes, "string_ok", ANNOTATABLE),
        symmetric=_set(notes, "symmetric", SYMMETRIC),
        non_relation_keys=_set(notes, "non_relation_keys", frozenset()) | NON_RELATION_KEYS,
    )
    vault_section = data.get("vault") if isinstance(data.get("vault"), dict) else {}
    syllabus_section = data.get("syllabus") if isinstance(data.get("syllabus"), dict) else {}
    return VaultRules(
        vocabulary=vocabulary,
        state_dir=_path(vault_section, "state_dir", DEFAULT_STATE_DIR),
        syllabus_dir=_path(syllabus_section, "dir", DEFAULT_SYLLABUS_DIR),
        from_file=True,
    )
