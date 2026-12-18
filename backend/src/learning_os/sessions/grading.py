"""decisions.md #44, #76: turning a finished session's grades into evidence.

Grading itself (reading the conversation and judging each planned
concept) is the tutor's job, not the backend's: an agent grades with the
tutor skill's rubric, and this repo's own chat and voice clients run the
same rubric through their model (`clients/grading.py`). Either way the
grades arrive through `finish_session`, and this module only records them.
"""

from datetime import UTC, datetime

from learning_os.mistakes.models import Evidence
from learning_os.session_log import SessionLog
from learning_os.sessions.models import ConceptGrade

# decisions.md #63: version stamp recorded on the session ledger so a
# future grading change can distinguish old grades from new ones without
# re-reading transcripts. v2 added response_technicity (#68); v3 removed it
# again (#75); v4 (#76): grades are handed in by the client that tutored,
# the rubric unchanged.
GRADER_VERSION = "session_grading/v4"


def grades_to_evidence(
    session_id: str,
    domain: str,
    concepts: list[str],
    grades: list[ConceptGrade],
    log: SessionLog | None = None,
) -> list[Evidence]:
    """Every planned concept gets exactly one Evidence row, even if the
    grades omit one (it defaults to not_reached rather than being silently
    dropped). Grades for concepts that weren't planned are ignored: the
    plan is what the session was scheduled to test.

    Each grade's rationale (required on ConceptGrade, but not a column on
    Evidence itself) is written to `log` when given, so a
    correct_with_application grade's justification is sampleable
    afterward against pedagogy.md's "cite the real transfer exchange, not
    a fluent-sounding transcript" requirement."""
    graded = {grade.concept.lower(): grade for grade in grades}

    now = datetime.now(UTC)
    evidence = []
    for concept in concepts:
        grade = graded.get(concept.lower())
        if grade is None:
            evidence.append(
                Evidence(
                    domain=domain,
                    concept=concept,
                    timestamp=now,
                    outcome="not_reached",
                    quality=0.0,
                    source="session_grading",
                    session_id=session_id,
                )
            )
            if log is not None:
                log.write(f"GRADE: {concept} -> not_reached (no grade was given for this concept)")
        else:
            evidence.append(
                Evidence(
                    domain=domain,
                    concept=concept,
                    timestamp=now,
                    outcome=grade.outcome,
                    quality=grade.quality,
                    source="session_grading",
                    session_id=session_id,
                )
            )
            if log is not None:
                log.write(f"GRADE: {concept} -> {grade.outcome} ({grade.rationale})")
    return evidence
