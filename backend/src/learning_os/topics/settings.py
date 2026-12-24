"""decisions.md #92 step 3: the learner's study settings, with defaults."""

from learning_os.mistakes import store

#: Starting values the user agreed to (2026-12-20); hand-picked, not
#: fitted, and the learner changes them with set_session_limits.
DEFAULT_LIMITS = {"new_topics_per_session": 2, "new_items_per_session": 5}


def session_limits() -> dict[str, int]:
    return DEFAULT_LIMITS | store.query_study_settings()
