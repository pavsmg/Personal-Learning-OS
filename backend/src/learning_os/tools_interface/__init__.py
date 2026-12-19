from learning_os.career import get_cv_strengths
from learning_os.language import get_curriculum, get_language_profile
from learning_os.mistakes import (
    estimate_mastery,
    get_learning_profile,
    get_recent_mistakes,
    list_patterns,
    recommend_review,
    record_pattern,
    save_mistake,
    search_mistakes,
    update_pattern,
)
from learning_os.retrieval import get_note, related_notes, search_notes
from learning_os.sessions import create_session, finish_session, summarize_session
from learning_os.tools_interface.registry import TOOLS, Tool, call_tool, register

register("search_notes", "Keyword/full-text search over vault notes.", search_notes)
register("get_note", "Fetch a single note's full content and metadata by title.", get_note)
register(
    "related_notes",
    "1-hop wikilink graph traversal (outgoing links + backlinks) for a note.",
    related_notes,
)

register(
    "get_learning_profile",
    "Per-domain, per-concept mastery estimates for the learner.",
    get_learning_profile,
)
register(
    "estimate_mastery",
    "Estimate conceptual understanding of a single concept within a domain, from both recorded "
    "mistakes and end-of-session graded evidence. Returns null when nothing has ever been "
    "recorded for it: that means no evidence either way, not that the concept is understood.",
    estimate_mastery,
)
register(
    "recommend_review",
    "Recommend concepts worth reviewing, optionally scoped to a domain.",
    recommend_review,
)

register("search_mistakes", "Search past mistakes by concept/explanation text.", search_mistakes)
register(
    "save_mistake",
    "Record a mistake the learner just made and you corrected. If it is an instance of a recurring error "
    "pattern, name it in `pattern` (and `pattern_area` if the pattern's area differs from the domain): the "
    "mistake is then also recorded as an occurrence of that pattern. Pass the session's `session_id` "
    "when you have one.",
    save_mistake,
)
register(
    "get_recent_mistakes",
    "Fetch the most recent mistakes, optionally scoped to a domain.",
    get_recent_mistakes,
)

register(
    "list_patterns",
    "Recurring error patterns the learner has (not single mistakes): name, kind (knowledge / habit / "
    "transfer / fluency, or empty), status (active / watching / resolved), diagnosis, times seen and recent "
    "examples, most recent first. Check the area's active patterns at the start of a session.",
    list_patterns,
)
register(
    "record_pattern",
    "Record one occurrence of a recurring error pattern, creating the pattern if it's new. Use it for slips "
    "that recur across topics or aren't about one concept (a habit, a rule carried over from another "
    "command or language, effortful fluency). For a mistake on a concept, use save_mistake with `pattern`.",
    record_pattern,
)
register(
    "update_pattern",
    "Change a pattern's status (resolved after 2 clean sessions in a row; watching in between), its kind "
    "once the evidence shows why it recurs, or its diagnosis; or link it to vault notes (`related_concepts`, "
    "titles the backend returned).",
    update_pattern,
)
register("create_session", "Plan a new learning session for a topic.", create_session)
register(
    "finish_session",
    "Close a session and record how the learner did. Pass grades: one per planned concept, judged by you "
    "with the tutor skill's grading rubric (outcome, quality, a rationale citing the exchange). Without "
    "grades the session is closed ungraded. Calling it again after grading records nothing.",
    finish_session,
)
register("summarize_session", "Produce a summary of a finished session.", summarize_session)

register(
    "get_language_profile",
    "Fetch a learner's profile for a specific language (delegates to Language-Lab).",
    get_language_profile,
)
register("get_curriculum", "Fetch the curriculum/roadmap for a specific language.", get_curriculum)

register(
    "get_cv_strengths",
    "Concepts the learner has demonstrated solid understanding of in tracked sessions, most foundational "
    "first, as data for CV lines. Empty means nothing to claim yet. For job fit, compare the job's "
    "requirements against get_learning_profile (see the tutor skill's career guidance).",
    get_cv_strengths,
)

__all__ = ["TOOLS", "Tool", "call_tool"]
