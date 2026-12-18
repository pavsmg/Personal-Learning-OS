"""decisions.md #78: the tutor skill is the only copy of the tutoring rules
and the grading rubric. Agents load it from `skills/learning-os-tutor/`;
this repo's own clients read the same files, so every client tutors and
grades the same way."""

from functools import cache
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[4] / "skills" / "learning-os-tutor"


@cache
def read_reference(name: str) -> str:
    """A file under the skill's `references/`, e.g. `tutoring.md`."""
    return (SKILL_DIR / "references" / name).read_text(encoding="utf-8").strip()
