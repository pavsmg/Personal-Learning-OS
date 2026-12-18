"""decisions.md #81: import the practice labs' MISTAKES.md files as error
patterns, once. Both labs (Language-Lab, the Linux lab) use the same
maintained format:

    - **pattern** (seen Nx) — description. Status: Active <optional remark>

Each entry becomes a pattern with that status, and N occurrences carrying
the description as their example (the files keep no dates per
occurrence, so they're stamped with the import time). A remark after the
status word becomes the diagnosis. Patterns already in the area are
skipped, so re-running is a no-op."""

import argparse
import re
from datetime import UTC, datetime
from pathlib import Path

from learning_os.mistakes import store
from learning_os.mistakes.service import MAX_EXPLANATION_CHARS

ENTRY_RE = re.compile(
    r"^- \*\*(?P<name>.+?)\*\* \(seen (?P<count>\d+)x\) — (?P<description>.+?)\s*"
    r"Status: (?P<status>Active|Watching|Resolved)\b(?P<remark>.*)$"
)


def parse_pattern_file(text: str) -> list[dict]:
    entries = []
    for line in text.splitlines():
        match = ENTRY_RE.match(line.strip())
        if match:
            remark = match.group("remark").strip(" —-()").strip()
            entries.append(
                {
                    "name": match.group("name").strip(),
                    "count": max(1, int(match.group("count"))),
                    "description": match.group("description").strip(),
                    "status": match.group("status").lower(),
                    "remark": remark,
                }
            )
    return entries


def import_patterns(text: str, area: str, source: str) -> list[str]:
    """Imports the entries of one MISTAKES.md text into `area`. Returns the
    names of the patterns it created."""
    existing = {p.name.lower() for p in store.query_patterns(area=area)}
    now = datetime.now(UTC)
    created = []
    for entry in parse_pattern_file(text):
        if entry["name"].lower() in existing:
            continue
        pattern_id = store.upsert_pattern(area, entry["name"], source, now)
        for _ in range(entry["count"]):
            store.insert_occurrence(pattern_id, now, entry["description"][:MAX_EXPLANATION_CHARS], source)
        store.update_pattern(area, entry["name"], now, status=entry["status"], diagnosis=entry["remark"] or None)
        existing.add(entry["name"].lower())
        created.append(entry["name"])
    return created


def run() -> None:
    parser = argparse.ArgumentParser(description="Import a practice lab's MISTAKES.md as error patterns.")
    parser.add_argument("file", type=Path, help="A MISTAKES.md in the labs' format.")
    parser.add_argument("--area", required=True, help="The skill, e.g. linux, python, english.")
    parser.add_argument("--source", required=True, help="Where it came from, e.g. linux-practice-lab.")
    args = parser.parse_args()
    created = import_patterns(args.file.read_text(encoding="utf-8"), args.area.lower(), args.source)
    print(f"{args.area}: imported {len(created)} new pattern(s) from {args.file}")


if __name__ == "__main__":
    run()
