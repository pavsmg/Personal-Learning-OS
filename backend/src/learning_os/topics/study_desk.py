"""decisions.md #92, step 4: the Study Desk as a source of topics.

The study-notes skill (in the vault) writes study drafts into the vault's
`Study Desk/` folder and logs each run in `Study Desk/_Study log.md`, one
checkbox per note: "- [ ] Created [[X]] → ..." for a new draft, "- [ ]
Updated [[Y]]: ..." for an existing note it added to. The learner ticks an
item once they've answered its prompts, and moves a draft out of the
folder when they consider it ready.

So a note still in the folder, or an unticked log item, says "this needs
studying". Read-only (#70): this module never writes to the vault.
Answering a draft's prompts is self-study nothing here can verify, so the
topic stays `new` until it's tested."""

import re
from dataclasses import dataclass
from typing import Literal

from learning_os.config import get_settings
from learning_os.retrieval.index import get_vault_index

STUDY_DESK_DIR = "Study Desk"
STUDY_LOG = "_Study log.md"

_UNLOGGED = 1_000_000
_UNTICKED = re.compile(r"^\s*- \[ \]\s*(?P<verb>Created|Updated)?\s*\[\[(?P<target>[^\]|#]+)")


@dataclass(frozen=True)
class StudyDeskEntry:
    title: str
    #: "draft": a note in the Study Desk folder (or logged as created);
    #: "updated": an existing note the skill added to, not yet studied.
    kind: Literal["draft", "updated"]
    #: Position in the study log, oldest first; drafts the log doesn't
    #: mention come after every logged one.
    order: int


def study_desk_topics() -> dict[str, StudyDeskEntry]:
    """Topics the Study Desk says need studying, keyed by lowercased title:
    the folder's notes (not the log itself) and the log's unticked items.
    Empty when the vault has no Study Desk."""
    vault = get_settings().vault_path
    entries: dict[str, StudyDeskEntry] = {}
    root = vault.resolve()
    for note in get_vault_index(vault).notes():
        try:
            parts = note.path.resolve().relative_to(root).parts
        except ValueError:
            continue
        if len(parts) >= 2 and parts[0] == STUDY_DESK_DIR and parts[-1] != STUDY_LOG:
            entries[note.title.lower()] = StudyDeskEntry(note.title, "draft", _UNLOGGED)
    try:
        log = (vault / STUDY_DESK_DIR / STUDY_LOG).read_text(encoding="utf-8")
    except OSError:
        return entries
    for position, line in enumerate(log.splitlines()):
        match = _UNTICKED.match(line)
        if not match:
            continue
        title = match.group("target").strip()
        kind = "updated" if match.group("verb") == "Updated" else "draft"
        current = entries.get(title.lower())
        if current is None or current.order == _UNLOGGED:
            entries[title.lower()] = StudyDeskEntry(current.title if current else title, kind, position)
    return entries


def in_study_desk_folder(title: str) -> bool:
    entry = study_desk_topics().get(title.strip().lower())
    return entry is not None and entry.kind == "draft"
