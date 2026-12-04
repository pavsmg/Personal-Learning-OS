import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import yaml

from learning_os.retrieval.models import Note

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
WIKILINK_RE = re.compile(r"(!?)\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
TAG_RE = re.compile(r"(?<![\w#])#([a-z][a-z0-9_-]*)\b")
HEADING_RE = re.compile(r"^#{1,6}\s")
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".pdf"}

#: decisions.md #68: optional `technicity:` frontmatter scale (1-5) for
#: vault notes. Same rubric the end-of-session grader applies to learner
#: responses, so the two sides are comparable offline. Missing or
#: out-of-range values are None (untyped fallback), never a default --
#: absence of a label is not evidence of any level.
TECHNICITY_MIN = 1
TECHNICITY_MAX = 5


def parse_technicity(frontmatter: dict) -> int | None:
    """Optional 1-5 technicity level from a note's frontmatter.

    Accepts ints and int-valued strings/floats ("3", 3.0); anything
    missing, non-numeric, or outside 1-5 returns None.
    """
    raw = (frontmatter or {}).get("technicity")
    if raw is None:
        return None
    try:
        value = int(raw) if not isinstance(raw, bool) else None
        if value is None:
            return None
        # Reject non-integral floats ("3.5") rather than truncating.
        if isinstance(raw, float) and raw != float(value):
            return None
        if isinstance(raw, str) and str(value) != raw.strip():
            # Allow surrounding whitespace but not "3.0"/"3/5"/"high".
            try:
                if float(raw.strip()) != float(value):
                    return None
            except ValueError:
                return None
    except (TypeError, ValueError):
        return None
    if not TECHNICITY_MIN <= value <= TECHNICITY_MAX:
        return None
    return value


def iter_markdown_files(vault_path: Path):
    for dirpath, dirnames, filenames in os.walk(vault_path):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.endswith(".md"):
                yield Path(dirpath) / name


def parse_frontmatter(text: str) -> tuple[dict, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return {}, text
    if not isinstance(data, dict):
        return {}, text
    return data, text[match.end():]


def extract_links(body: str) -> list[str]:
    targets = []
    for is_embed, target in WIKILINK_RE.findall(body):
        target = target.strip()
        if is_embed or not target:
            continue
        if Path(target).suffix.lower() in IMAGE_EXTENSIONS:
            continue
        targets.append(target)

    seen: set[str] = set()
    result = []
    for target in targets:
        if target.lower() not in seen:
            seen.add(target.lower())
            result.append(target)
    return result


def extract_tags(body: str) -> list[str]:
    tags = []
    for line in body.splitlines():
        if HEADING_RE.match(line):
            continue
        tags.extend(TAG_RE.findall(line))

    seen: set[str] = set()
    result = []
    for tag in tags:
        if tag not in seen:
            seen.add(tag)
            result.append(tag)
    return result


def load_note(path: Path) -> Note:
    text = path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(text)
    return Note(
        title=path.stem,
        path=path.resolve(),
        frontmatter=frontmatter,
        tags=extract_tags(body),
        body=body.strip(),
        outgoing_links=extract_links(body),
    )


def load_vault(vault_path: Path) -> dict[str, Note]:
    notes: dict[str, Note] = {}
    for path in iter_markdown_files(vault_path):
        try:
            note = load_note(path)
        except Exception:
            continue
        # Keyed by title, so two files sharing one title collapse to a single
        # entry and the last one walked silently wins. That is a real vault
        # authoring error, not something to resolve here -- `find_collisions`
        # reports it from the filesystem, which is the only place it is still
        # visible. Deliberately not raising: one bad pair must not make the
        # whole vault unreadable.
        notes[note.title.lower()] = note
    return notes


#: Suffixes stripped only for the lowest-confidence collision tier. Real
#: distinct concepts differ by exactly these letters (HTTP/HTTPS, FLOP/FLOPS,
#: FTP/FTPS), so this tier is review-only and never reported as an error.
_NOISY_SUFFIXES = ("ing", "ion", "es", "s")


def _squash(title: str) -> str:
    """Case, spacing and punctuation removed -- `Text pre-processing` and
    `Text Preprocessing` land on the same key, `HTTP` and `HTTPS` do not.

    `+` and `#` survive: they are the whole difference between real, distinct
    concepts in a technical vault (`C`/`C++`/`C#`, `HFS`/`HFS+`), so stripping
    them would manufacture a false collision in the tier meant to be trusted.
    """
    return re.sub(r"[^a-z0-9+#]+", "", title.lower())


def _squash_loose(title: str) -> str:
    squashed = _squash(title)
    for suffix in _NOISY_SUFFIXES:
        if squashed.endswith(suffix) and len(squashed) > len(suffix) + 2:
            return squashed[: -len(suffix)]
    return squashed


@dataclass(frozen=True)
class Collision:
    """Files whose titles collide. `tier` says how much to trust it:

    - ``exact``: same title ignoring case. These share one key in
      `load_vault`, so one note silently replaces the other -- always a
      real bug, in the vault *and* in anything reading it.
    - ``punctuation``: same once case, spaces and punctuation are removed.
      High precision; nearly always one concept written twice.
    - ``suffix``: same once a trailing plural/gerund is also removed.
      Review-only -- it has real false positives by construction.
    """

    tier: str
    key: str
    paths: list[Path]


def find_collisions(vault_path: Path) -> list[Collision]:
    """Title collisions, most severe tier first.

    Reads the filesystem rather than `load_vault`, because the `exact` tier
    is invisible by the time the vault is a dict keyed by title -- the bug
    has already happened. A file is reported in the most severe tier it
    qualifies for and never repeated in a weaker one.
    """
    by_exact: dict[str, list[Path]] = defaultdict(list)
    for path in iter_markdown_files(vault_path):
        by_exact[path.stem.lower()].append(path)

    collisions = [
        Collision(tier="exact", key=key, paths=sorted(paths))
        for key, paths in by_exact.items()
        if len(paths) > 1
    ]
    claimed = {path for collision in collisions for path in collision.paths}

    for tier, squash in (("punctuation", _squash), ("suffix", _squash_loose)):
        grouped: dict[str, list[Path]] = defaultdict(list)
        for key, paths in by_exact.items():
            for path in paths:
                if path not in claimed:
                    grouped[squash(key)].append(path)
        for key, paths in grouped.items():
            if len({p.stem.lower() for p in paths}) > 1:
                collisions.append(Collision(tier=tier, key=key, paths=sorted(paths)))
                claimed.update(paths)

    order = {"exact": 0, "punctuation": 1, "suffix": 2}
    return sorted(collisions, key=lambda c: (order[c.tier], c.key))
