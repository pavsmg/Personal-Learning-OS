"""decisions.md #69: the vault's knowledge tree, as its own robots computed it.

The vault organizes its maps into one tree (`part-of`) and lets notes
inherit labels from their home map -- a field tag, and one level finer, a
`domain:`. The vault's `map_check.py` already works out each note's home
and inherited domain and writes them to `<state_dir>/maps.json` every day.
This module reads that file rather than re-deriving the tree here, so the
inheritance rules live in exactly one place.

No file, an unreadable file, or a note the tree doesn't reach all mean the
same thing: no tree domain, and every caller falls back to what it did
before this existed.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from learning_os.retrieval.freshness import per_vault_version
from learning_os.retrieval.vault_rules import load_vault_rules

MAPS_FILE = "maps.json"


@dataclass(frozen=True)
class TreeDomain:
    domain: str
    #: The map the note was inherited from (vault-relative path).
    home: str
    #: False when the note's possible homes disagree, or the home is a
    #: concept note that merely contains a list -- worth knowing, not a
    #: reason to ignore the value.
    certain: bool


@dataclass(frozen=True)
class KnowledgeTree:
    by_path: dict[str, TreeDomain]
    by_stem: dict[str, TreeDomain]

    def domain_for(self, note_path: Path, vault_path: Path) -> TreeDomain | None:
        """Look a note up by its vault-relative path, then by its lowercased
        title for notes that moved folders since the file was generated."""
        try:
            relative = note_path.relative_to(vault_path).as_posix()
        except ValueError:
            relative = None
        if relative is not None and relative in self.by_path:
            return self.by_path[relative]
        return self.by_stem.get(note_path.stem.lower())


EMPTY_TREE = KnowledgeTree(by_path={}, by_stem={})


@per_vault_version  # decisions.md #88
def get_knowledge_tree(vault_path: Path) -> KnowledgeTree:
    rules = load_vault_rules(vault_path)
    try:
        data = json.loads((vault_path / rules.state_dir / MAPS_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return EMPTY_TREE
    expected = data.get("expected_domain") if isinstance(data, dict) else None
    if not isinstance(expected, dict):
        return EMPTY_TREE

    by_path: dict[str, TreeDomain] = {}
    stems: dict[str, list[TreeDomain]] = {}
    for path, entry in expected.items():
        if not isinstance(entry, dict) or not isinstance(entry.get("domain"), str):
            continue
        item = TreeDomain(domain=entry["domain"], home=str(entry.get("home", "")), certain=bool(entry.get("certain")))
        by_path[path] = item
        stems.setdefault(Path(path).stem.lower(), []).append(item)
    # A title shared by two notes in different folders is ambiguous; leave it
    # out of the title fallback rather than guess.
    by_stem = {stem: items[0] for stem, items in stems.items() if len(items) == 1}
    return KnowledgeTree(by_path=by_path, by_stem=by_stem)
