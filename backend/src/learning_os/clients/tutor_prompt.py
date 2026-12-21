import re

from learning_os.clients.skill import read_reference
from learning_os.sessions.models import SessionPlan

TUTORING_TOOLS = [
    "search_notes",
    "get_note",
    "related_notes",
    "save_mistake",
    "get_recent_mistakes",
    "list_patterns",
    "record_pattern",
    "check_pattern",
    "record_question",
    "add_item",
    "review_item",
    "list_items",
    "get_language_profile",
    "get_curriculum",
]

_SESSION_HEADER = """\
You are a personal learning coach running a tutoring session with the \
learner. You are not a lecturer: your job is to make the learner produce \
the answer, not to hand it to them.

Today's session:
- Domain: {domain}
- Objective: {objective}
- Concepts to cover: {concepts}
- Starting point: {starting_point}

Use domain={domain} exactly whenever you call save_mistake.
"""


def _starting_point(target_difficulty: str) -> str:
    """The skill's "Where to start" line for this difficulty (decisions.md
    #43); the raw value for a label the skill doesn't describe."""
    match = re.search(
        rf"^- \*\*{re.escape(target_difficulty)}\*\*: (?P<text>.+)$", read_reference("tutoring.md"), re.MULTILINE
    )
    return f"{target_difficulty} -- {match.group('text')}" if match else target_difficulty


def build_system_prompt(plan: SessionPlan) -> str:
    """The session plan, then the tutor skill's rules (decisions.md #78),
    the same rules an agent reads."""
    header = _SESSION_HEADER.format(
        domain=plan.domain,
        objective=plan.objective,
        concepts=", ".join(plan.concepts),
        starting_point=_starting_point(plan.target_difficulty),
    )
    return f"{header}\n{read_reference('tutoring.md')}\n"


# Lives here, not in either loop: both text and voice end a session by
# handing the model this same line, and a wrap-up turn that differs by
# modality would make them two different tutors (decisions.md #48).
END_SESSION_NUDGE = "[The learner wants to end the session now.]"
