from learning_os.career import get_cv_strengths
from learning_os.language import get_curriculum, get_language_profile
from learning_os.mistakes import (
    check_pattern,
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
from learning_os.topics import (
    add_item,
    get_topic,
    list_items,
    list_priorities,
    list_topics,
    record_question,
    review_item,
    set_priority,
    set_session_limits,
    study_queue,
)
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
    "Per-domain, per-concept mastery estimates for the learner: conceptual_understanding (what the evidence "
    "showed), and its memory model: stability_days, recall_now (predicted chance of recalling it today, which "
    "falls with time) and next_review.",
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
    "transfer / fluency, or empty), status (active / watching / resolved), diagnosis, times seen, recent "
    "examples, and its memory model: clean checks, stability_days, next_check, `due` (check it this "
    "session) and `needs_new_approach` (keeps relapsing; change how you work on it). Most recent first. "
    "At the start of a session, list the area's patterns; `due_only=true` gives the ones to check, most "
    "overdue first.",
    list_patterns,
)
register(
    "record_pattern",
    "Record one occurrence of a recurring error pattern, creating the pattern if it's new. Use it for slips "
    "that recur across topics or aren't about one concept (a habit, a rule carried over from another "
    "command or language, effortful fluency). For a mistake on a concept, use save_mistake with `pattern`. "
    "A slip on a check you set up for the pattern is recorded here too.",
    record_pattern,
)
register(
    "check_pattern",
    "Record a clean check of a pattern: you set up a task where the slip could happen (the learner "
    "produces it from scratch, not recognises it) and it didn't. Only deliberate checks count, not a "
    "session where the pattern simply didn't come up. The pattern's status and next check follow from "
    "its slips and clean checks; there is no setting them by hand.",
    check_pattern,
)
register(
    "update_pattern",
    "Change a pattern's kind once the evidence shows why it recurs, or its diagnosis; or link it to vault "
    "notes (`related_concepts`, titles the backend returned). `kind_confirmed=true` once the learner said why "
    "it happens (ask at the end of a session); a kind you set alone stays a guess. Its status isn't set here: "
    "it follows from record_pattern and check_pattern.",
    update_pattern,
)
register(
    "record_question",
    "Record a question that shows the learner doesn't know a topic yet: \"what is X?\", \"how does X work?\", "
    "\"what's the difference between X and Y?\". Answer it first, then record it. `topic`: the vault note's title "
    "if search_notes finds one, else a short name; a language's grammar point as \"Japanese: で vs に\" with "
    "domain the language. `forgotten=true` when the learner says they knew it and lost it (\"remind me...\"): "
    "it then counts as a failed recall. Not for questions about the task at hand.",
    record_question,
)
register(
    "get_topic",
    "One topic's place in its life cycle: stage (new / learning / review / relearning), origins (vault, asked), "
    "how often the learner asked about it, and its memory model if it was ever tested. Works for any title.",
    get_topic,
)
register(
    "list_topics",
    "Topics the learner was tested on or asked about, most recently active first, with stage and origins. "
    "Filter by stage and/or origin, e.g. stage=new, origin=asked: asked about, never studied.",
    list_topics,
)
register(
    "add_item",
    "Start tracking one exact fact under a topic (cue -> answer: a keybinding, a command flag, a word), with its "
    "own review schedule. Only after asking the learner and hearing yes (confirmed_by_learner=true). Refuses a "
    "near-duplicate of one of the topic's items and names it: review that one instead. For a word, `direction`: "
    "production (lacked while speaking; cue the meaning, answer the word) or recognition (met in a sentence; cue "
    "the word, answer the meaning), and `context`: the sentence.",
    add_item,
)
register(
    "review_item",
    "Record what happened when a tracked item came up: asked (the learner asked for it), missed, hard (right "
    "with effort) or recalled (right, from scratch). Use the item's cue as list_items gives it.",
    review_item,
)
register(
    "list_items",
    "Tracked items (exact facts) with their memory model: stage, times asked, lapses, recall_now, next_review, "
    "`due`, `needs_new_approach`. Optionally for one topic; `due_only=true` gives the ones to ask, most overdue "
    "first.",
    list_items,
)
register(
    "set_priority",
    "Set how much a field matters to the learner: priority (studied first), normal (default) or ignore (kept out "
    "of the queue; questions still recorded quietly). The field is a vault domain (linux), a vault map (Linux "
    "Kernel) or one topic (a note title like VIM); the finer one wins. Only when the learner asks for it.",
    set_priority,
)
register(
    "set_session_limits",
    "Change how much new material one session may bring: new topics in a plan, new items added (starting at 2 "
    "and 5). Only when the learner asks for it.",
    set_session_limits,
)
register(
    "list_priorities",
    "The learner's tiers (fields set to priority or ignore), the per-session limits, and the vault's domains and "
    "maps a tier can be set on.",
    list_priorities,
)
register(
    "study_queue",
    "What to study next: topics due for review, new topics the learner asked about (up to the limit), due items, "
    "priority fields first, ignored and unfiled ones left out; plus `suggestions`: off-interest topics asked "
    "about often, worth offering as a priority.",
    study_queue,
)
register(
    "create_session",
    "Plan a new learning session for a topic. The plan gives each concept its stage (new / learning / review / "
    "relearning): teach by stage, per the tutor skill.",
    create_session,
)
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
    "Concepts the learner has demonstrated solid understanding of in tracked sessions and still remembers "
    "(predicted recall today 0.7 or more), most foundational first, as data for CV lines. Empty means nothing to claim yet. For job fit, compare the job's "
    "requirements against get_learning_profile (see the tutor skill's career guidance).",
    get_cv_strengths,
)

__all__ = ["TOOLS", "Tool", "call_tool"]
