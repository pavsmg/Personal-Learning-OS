"""decisions.md #92, step 3: fields and tiers.

A field is one of the vault's domains or maps, as the vault's robots keep
them (#70): a note's domain (the planner's `infer_domain`, the tree's
inherited domain first) and its home map (`maps.json`). The learner gives
fields a tier: priority, normal (the default) or ignore.

A tier can also be set on one topic (a note title, or a topic from the
learner's questions), the finest level: a note like `VIM` may sit in no
domain or map at all.

A topic's tier: one set on the topic itself wins, then one set on one of
its maps, then on its domains (the finer choice wins); among several at
the same level, priority beats ignore (any interest counts). A topic with
no field and no tier of its own (asked about, no note, no domain) is
"unfiled", kept out of the queue like an ignored one."""

import difflib
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from learning_os.config import get_settings
from learning_os.mistakes import store
from learning_os.retrieval.freshness import per_vault_version
from learning_os.retrieval.index import get_vault_index
from learning_os.retrieval.tree import get_knowledge_tree

Tier = Literal["priority", "normal", "ignore"]
TopicTier = Literal["priority", "normal", "ignore", "unfiled"]

#: Not fields: the planner's fallback domain, and the domain its folder
#: guess gives a note in the vault's Study Desk (decisions.md #92 step 4).
_NOT_FIELDS = {"general", "study-desk"}


class _VaultFields:
    def __init__(self, by_title: dict[str, tuple[str, ...]], domains: set[str], maps: set[str]) -> None:
        self.by_title = by_title
        self.domains = domains
        self.maps = maps

    def canonical(self, field: str) -> str | None:
        wanted = field.strip().lower()
        return next((f for f in sorted(self.domains | self.maps) if f.lower() == wanted), None)


@per_vault_version  # decisions.md #88: follows the vault's commit
def _vault_fields(vault_path: Path) -> _VaultFields:
    # Imported here: sessions imports topics (the queue), not the reverse.
    from learning_os.sessions.service import infer_domain

    tree = get_knowledge_tree(vault_path)
    root = vault_path.resolve()
    by_title: dict[str, tuple[str, ...]] = {}
    domains: set[str] = set()
    maps: set[str] = set()
    for note in get_vault_index(vault_path).notes():
        fields = []
        domain = infer_domain(note)
        if domain and domain not in _NOT_FIELDS:
            fields.append(domain)
            domains.add(domain)
        found = tree.domain_for(note.path.resolve(), root)
        if found and found.home:
            home = Path(found.home).stem
            fields.append(home)
            maps.add(home)
        by_title[note.title.lower()] = tuple(dict.fromkeys(fields))
    return _VaultFields(by_title, domains, maps)


def vault_fields() -> _VaultFields:
    return _vault_fields(get_settings().vault_path)


def note_fields(title: str) -> list[str]:
    return list(vault_fields().by_title.get(title.strip().lower(), ()))


def topic_tier(title: str, fields: list[str], priorities: dict[str, str] | None = None) -> TopicTier:
    priorities = {k.lower(): v for k, v in (store.query_priorities() if priorities is None else priorities).items()}
    own = priorities.get(title.strip().lower())
    if own:
        return own  # type: ignore[return-value]
    if not fields:
        return "unfiled"
    known = vault_fields()
    maps = {m.lower() for m in known.maps}
    lowered = [f.lower() for f in fields]
    for group in ([f for f in lowered if f in maps], [f for f in lowered if f not in maps]):
        tiers = {priorities[f] for f in group if f in priorities}
        if tiers:
            return "priority" if "priority" in tiers else "ignore"
    return "normal"


def check_field(field: str) -> str:
    """The field's own spelling: a vault domain or map, a note title, or a
    topic from the learner's questions or items. ValueError naming the
    closest domains and maps otherwise."""
    known = vault_fields()
    canonical = known.canonical(field)
    if canonical is not None:
        return canonical
    note = get_vault_index(get_settings().vault_path).get(field)
    if note is not None:
        return note.title
    wanted = field.strip().lower()
    for topic in [q.topic for q in store.query_questions()] + [i.topic for i in store.query_items()]:
        if topic.lower() == wanted:
            return topic
    close = difflib.get_close_matches(wanted, sorted(f.lower() for f in known.domains | known.maps), n=5)
    hint = f" Closest: {', '.join(close)}." if close else ""
    raise ValueError(
        f"{field!r} is not a vault domain, map, note or known topic.{hint} list_priorities lists the domains and maps."
    )


def now() -> datetime:
    return datetime.now(UTC)
