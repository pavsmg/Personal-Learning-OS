"""decisions.md #44, #76: the grading pass a client runs over its own
session log. The backend never runs it; see test_sessions_grading.py for
how the resulting grades are recorded."""

from learning_os.clients.grading import grade_session_log, grade_transcript
from learning_os.clients.grading_prompt import build_grading_prompt
from learning_os.clients.llm_client import LLMReply, ToolCallRequest
from learning_os.session_log import SessionLog
from learning_os.sessions.models import SessionPlan


class FakeChat:
    def __init__(self, reply: LLMReply):
        self._reply = reply
        self.calls: list[dict] = []

    def __call__(self, messages, tools, tool_choice=None):
        self.calls.append({"messages": messages, "tools": tools, "tool_choice": tool_choice})
        return self._reply


def grading_reply(grades: list[dict]) -> LLMReply:
    return LLMReply(
        content=None,
        tool_calls=[ToolCallRequest(id="call_1", name="record_session_grades", arguments={"grades": grades})],
    )


ONE_CORRECT = [{"concept": "Gradient descent", "outcome": "correct", "quality": 0.9, "rationale": "x"}]


def test_grading_prompt_warns_about_async_transcription_ordering():
    """decisions.md #61: a real voice session log showed a USER line
    appearing after the ASSISTANT reply it was actually answering, since
    transcription completes asynchronously. The grader needs to know this
    isn't necessarily out-of-order discussion."""
    prompt = build_grading_prompt("physics", ["Electromagnetism"], "...")

    assert "asynchronously" in prompt


def test_grade_transcript_forces_the_grading_tool_choice():
    chat = FakeChat(grading_reply(ONE_CORRECT))

    grade_transcript("classical-ml", ["Gradient descent"], "USER: ...", _chat_fn=chat)

    assert chat.calls[0]["tool_choice"] == {"type": "function", "function": {"name": "record_session_grades"}}
    assert chat.calls[0]["tools"][0]["function"]["name"] == "record_session_grades"


def test_grade_transcript_prompt_includes_domain_concepts_and_transcript():
    chat = FakeChat(grading_reply(ONE_CORRECT))

    grade_transcript("classical-ml", ["Gradient descent"], "USER: mixed up the sign", _chat_fn=chat)

    prompt = chat.calls[0]["messages"][0]["content"]
    assert "classical-ml" in prompt
    assert "Gradient descent" in prompt
    assert "mixed up the sign" in prompt


def test_grade_transcript_returns_the_models_grades():
    chat = FakeChat(grading_reply([ONE_CORRECT[0]]))

    grades = grade_transcript("classical-ml", ["Gradient descent"], "...", _chat_fn=chat)

    assert [(g.concept, g.outcome) for g in grades] == [("Gradient descent", "correct")]


def _plan() -> SessionPlan:
    return SessionPlan(
        session_id="session-1",
        domain="classical-ml",
        objective="Review Gradient descent",
        concepts=["Gradient descent"],
        target_difficulty="foundational",
        expected_duration_minutes=15,
    )


def test_grade_session_log_reads_the_sessions_log(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    log = SessionLog("session-1")
    log.write("USER: the gradient points uphill")
    chat = FakeChat(grading_reply(ONE_CORRECT))

    grades = grade_session_log(_plan(), log, _chat_fn=chat)
    log.close()

    assert grades is not None and grades[0].outcome == "correct"
    assert "the gradient points uphill" in chat.calls[0]["messages"][0]["content"]


def test_grade_session_log_reports_a_failure_and_returns_none(tmp_path, monkeypatch, capsys):
    """A failed grading pass must not crash the client's teardown: the
    session is then closed as ungraded and can be regraded later."""
    monkeypatch.chdir(tmp_path)
    log = SessionLog("session-1")

    def boom(*args, **kwargs):
        raise RuntimeError("model unavailable")

    assert grade_session_log(_plan(), log, _chat_fn=boom) is None
    log.close()

    assert "session grading failed" in capsys.readouterr().err
    assert "GRADING FAILED: model unavailable" in log.path.read_text(encoding="utf-8")
