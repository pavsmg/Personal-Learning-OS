"""decisions.md #44, #76: the end-of-session grading pass, run by a client.

The backend records grades but never produces them (#76). An agent
grades a session it tutored itself, with the tutor skill's rubric; this
repo's chat and voice clients have no agent behind them, so they ask
their own model to grade the session log, then hand the grades to
`finish_session` exactly as an agent would.
"""

import sys
from typing import Any, Callable

from learning_os.clients.grading_prompt import build_grading_prompt
from learning_os.clients.llm_client import LLMReply, chat_completion
from learning_os.session_log import LOG_DIR, SessionLog
from learning_os.sessions.models import ConceptGrade, GradingResult, SessionPlan

ChatFn = Callable[..., LLMReply]

_RECORD_SESSION_GRADES_TOOL = {
    "type": "function",
    "function": {
        "name": "record_session_grades",
        "description": "Record the graded outcome for every planned concept in this session.",
        "parameters": GradingResult.model_json_schema(),
    },
}
_RECORD_SESSION_GRADES_TOOL_CHOICE = {"type": "function", "function": {"name": "record_session_grades"}}


def grade_transcript(
    domain: str, concepts: list[str], transcript: str, _chat_fn: ChatFn = chat_completion
) -> list[ConceptGrade]:
    """One judged pass over the transcript at session end (#44 point 2),
    not a per-turn tool call. A malformed response raises here; the
    caller decides what a failure means."""
    reply = _chat_fn(
        [{"role": "user", "content": build_grading_prompt(domain, concepts, transcript)}],
        [_RECORD_SESSION_GRADES_TOOL],
        tool_choice=_RECORD_SESSION_GRADES_TOOL_CHOICE,
    )
    arguments: dict[str, Any] = reply.tool_calls[0].arguments
    return GradingResult(**arguments).grades


def grade_session_log(
    plan: SessionPlan, log: SessionLog | None = None, _chat_fn: ChatFn = chat_completion
) -> list[ConceptGrade] | None:
    """Grades the session from its log (`logs/<session_id>.log`, the shared
    voice/text format). Best-effort: a failure is reported and returns
    None, so the session is closed as ungraded rather than crashing the
    client's teardown, and can be regraded later (`clients/backfill.py`)."""
    path = LOG_DIR / f"{plan.session_id}.log"
    transcript = path.read_text(encoding="utf-8") if path.exists() else ""
    try:
        return grade_transcript(plan.domain, plan.concepts, transcript, _chat_fn=_chat_fn)
    except Exception as exc:  # noqa: BLE001 -- grading is best-effort, must not crash session teardown
        print(f"[grading] session grading failed: {exc}", file=sys.stderr)
        if log is not None:
            log.write(f"GRADING FAILED: {exc}")
        return None
