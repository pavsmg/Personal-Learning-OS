"""decisions.md #72: study order, read from the syllabi the vault's robots write.

The vault's syllabus builder (its `curriculum-builder` skill) writes one
reference page per subject into `<vault>/<syllabus dir>/<node>.md`: a YAML
header, then `## ` sections and `- Topic · matches: `note.md`` lines, in
the order an authority (a curriculum, an exam syllabus, a textbook's
contents) teaches them. Order is the meaning of the page. This module reads
that order instead of computing one from typed `requires` edges here.

Format, as the builder specifies it:

    ## 1. Section
    - Topic · matches: `Folder/Note.md`, `Other.md`
    - Topic · matches: none
    - Topic · matches: none (untagged: `Hint.md`)

Only the backticked paths right after `matches:` are matches; anything in a
trailing parenthesis is a hint for the vault's own robots, not a match. The
root page (`tier: root`) lists fields, not a learning order, so it is left
out. No directory, or a page that doesn't parse, means no syllabus for that
node, never an error.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from learning_os.retrieval.freshness import per_vault_version
from learning_os.retrieval.loader import parse_frontmatter
from learning_os.retrieval.vault_rules import load_vault_rules

MATCHES_MARKER = "· matches:"
_LEADING_MATCHES_RE = re.compile(r"^((?:`[^`]+`\s*,?\s*)+)")
_BACKTICK_RE = re.compile(r"`([^`]+)`")


@dataclass(frozen=True)
class Topic:
    name: str
    section: str
    #: 1-based position in its syllabus, counting every topic, matched or not.
    position: int
    #: Vault-relative note paths, as the syllabus wrote them. Empty for `none`.
    matches: tuple[str, ...]


@dataclass(frozen=True)
class Syllabus:
    node: str
    tier: str
    #: True when the builder fell back to its own knowledge (no source
    #: reachable); worth saying to whoever uses the order.
    provisional: bool
    reviewed: str
    topics: tuple[Topic, ...]


@dataclass(frozen=True)
class Placement:
    """Where one note sits in one syllabus."""

    node: str
    position: int
    total: int
    section: str
    topic: str
    provisional: bool


@dataclass(frozen=True)
class SyllabusCoverage:
    syllabi: int
    topics: int
    matched_topics: int
    #: Distinct vault-relative paths any syllabus matches.
    notes: int

    def describe(self) -> str:
        return (
            f"{self.syllabi} syllabi, {self.topics} topics, {self.matched_topics} "
            f"matched to a note, {self.notes} distinct notes"
        )


def _matches(line: str) -> tuple[str, ...]:
    tail = line.split(MATCHES_MARKER, 1)[1].strip()
    leading = _LEADING_MATCHES_RE.match(tail)
    if not leading:
        return ()
    return tuple(_BACKTICK_RE.findall(leading.group(1)))


def parse_syllabus(text: str, fallback_node: str) -> Syllabus | None:
    """One syllabus page; None for the root page or a page with no topics."""
    header, body = parse_frontmatter(text)
    tier = str(header.get("tier", ""))
    if tier == "root":
        return None
    section = ""
    topics: list[Topic] = []
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- ") and MATCHES_MARKER in line:
            name = line[2:].split(MATCHES_MARKER, 1)[0].strip()
            topics.append(Topic(name=name, section=section, position=len(topics) + 1, matches=_matches(line)))
    if not topics:
        return None
    return Syllabus(
        node=str(header.get("node") or fallback_node),
        tier=tier,
        provisional=bool(header.get("provisional", False)),
        reviewed=str(header.get("reviewed", "")),
        topics=tuple(topics),
    )


@dataclass(frozen=True)
class SyllabusIndex:
    syllabi: dict[str, Syllabus]
    by_path: dict[str, tuple[Placement, ...]]
    by_stem: dict[str, tuple[Placement, ...]]

    @classmethod
    def from_syllabi(cls, syllabi: list[Syllabus]) -> "SyllabusIndex":
        by_path: dict[str, list[Placement]] = {}
        for syllabus in syllabi:
            for topic in syllabus.topics:
                for path in topic.matches:
                    placement = Placement(
                        node=syllabus.node,
                        position=topic.position,
                        total=len(syllabus.topics),
                        section=topic.section,
                        topic=topic.name,
                        provisional=syllabus.provisional,
                    )
                    placements = by_path.setdefault(path, [])
                    # A note matched twice in one syllabus keeps its first
                    # (earliest) place: that's when a learner meets it.
                    if all(existing.node != syllabus.node for existing in placements):
                        placements.append(placement)
        stems: dict[str, list[str]] = {}
        for path in by_path:
            stems.setdefault(Path(path).stem.lower(), []).append(path)
        # A title two matched paths share is ambiguous; leave it out of the
        # title fallback rather than guess, as tree.py does.
        by_stem = {stem: tuple(by_path[paths[0]]) for stem, paths in stems.items() if len(paths) == 1}
        return cls(
            syllabi={syllabus.node: syllabus for syllabus in syllabi},
            by_path={path: tuple(placements) for path, placements in by_path.items()},
            by_stem=by_stem,
        )

    def placements(self, note_path: Path, vault_path: Path) -> tuple[Placement, ...]:
        """Every syllabus a note is matched in, looked up by vault-relative
        path, then by title for a note that moved folders. Empty when no
        syllabus names it."""
        try:
            relative = note_path.relative_to(vault_path).as_posix()
        except ValueError:
            relative = None
        if relative is not None and relative in self.by_path:
            return self.by_path[relative]
        return self.by_stem.get(note_path.stem.lower(), ())

    def order(self, node: str) -> tuple[Topic, ...]:
        """A subject's topics in learning order; empty for an unknown node."""
        syllabus = self.syllabi.get(node)
        return syllabus.topics if syllabus else ()

    def coverage(self) -> SyllabusCoverage:
        topics = [topic for syllabus in self.syllabi.values() for topic in syllabus.topics]
        return SyllabusCoverage(
            syllabi=len(self.syllabi),
            topics=len(topics),
            matched_topics=sum(1 for topic in topics if topic.matches),
            notes=len(self.by_path),
        )


EMPTY_INDEX = SyllabusIndex(syllabi={}, by_path={}, by_stem={})


@per_vault_version  # decisions.md #88
def get_syllabus_index(vault_path: Path) -> SyllabusIndex:
    directory = vault_path / load_vault_rules(vault_path).syllabus_dir
    if not directory.is_dir():
        return EMPTY_INDEX
    syllabi = []
    for page in sorted(directory.glob("*.md")):
        try:
            text = page.read_text(encoding="utf-8")
        except OSError:
            continue
        syllabus = parse_syllabus(text, fallback_node=page.stem)
        if syllabus is not None:
            syllabi.append(syllabus)
    return SyllabusIndex.from_syllabi(syllabi)
