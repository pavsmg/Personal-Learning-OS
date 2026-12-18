"""decisions.md #44, #76: recording a session's grades as evidence. The
grades come from the tutor (an agent, or a client's grading pass); the
backend only records them."""

from learning_os.session_log import SessionLog
from learning_os.sessions.grading import grades_to_evidence
from learning_os.sessions.models import ConceptGrade


def grade(concept: str, outcome: str = "correct", quality: float = 0.9, rationale: str = "x", **extra) -> ConceptGrade:
    return ConceptGrade(concept=concept, outcome=outcome, quality=quality, rationale=rationale, **extra)


def test_matching_grades_case_insensitively():
    evidence = grades_to_evidence(
        "session-1",
        "classical-ml",
        ["Gradient descent"],
        [grade("gradient descent", "correct_with_application", 0.95, "cleared the transfer question")],
    )

    assert len(evidence) == 1
    assert evidence[0].concept == "Gradient descent"
    assert evidence[0].domain == "classical-ml"
    assert evidence[0].outcome == "correct_with_application"
    assert evidence[0].quality == 0.95
    assert evidence[0].source == "session_grading"
    assert evidence[0].session_id == "session-1"


def test_an_omitted_concept_is_not_reached():
    evidence = grades_to_evidence("session-1", "classical-ml", ["Gradient descent", "Optimizer"], [grade("Gradient descent")])

    by_concept = {e.concept: e for e in evidence}
    assert by_concept["Gradient descent"].outcome == "correct"
    assert by_concept["Optimizer"].outcome == "not_reached"
    assert by_concept["Optimizer"].quality == 0.0


def test_a_grade_for_an_unplanned_concept_is_ignored():
    evidence = grades_to_evidence("session-1", "classical-ml", ["Gradient descent"], [grade("Gradient descent"), grade("Backprop")])

    assert [e.concept for e in evidence] == ["Gradient descent"]


def test_the_rationale_is_written_to_the_session_log(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    log = SessionLog("session-1")

    grades_to_evidence(
        "session-1",
        "classical-ml",
        ["Gradient descent", "Optimizer"],
        [grade("Gradient descent", "correct_with_application", 0.95, "cleared the rocket-trajectory transfer question")],
        log=log,
    )
    log.close()

    contents = log.path.read_text(encoding="utf-8")
    assert "GRADE: Gradient descent -> correct_with_application" in contents
    assert "cleared the rocket-trajectory transfer question" in contents
    assert "GRADE: Optimizer -> not_reached" in contents


def test_the_grade_is_logged_with_its_rationale(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    log = SessionLog("session-1")

    grades_to_evidence("session-1", "classical-ml", ["Gradient descent"], [grade("Gradient descent", "partial", 0.6)], log=log)
    log.close()

    assert "GRADE: Gradient descent -> partial (x)" in log.path.read_text(encoding="utf-8")
