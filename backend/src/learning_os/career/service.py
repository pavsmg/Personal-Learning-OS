"""decisions.md #76: career data for an agent to write from.

The backend returns facts about what the learner has demonstrated; the
agent turns them into CV lines or compares them with a job description,
following the tutor skill (`references/career.md`). Nothing here calls a
model.
"""

from learning_os.career.models import CvStrength
from learning_os.mistakes import get_learning_profile
from learning_os.retrieval import concept_importance

#: Also the job-fit line in the tutor skill's career.md: at or above it a
#: tracked concept counts as a strength, below it as a gap.
STRENGTH_THRESHOLD = 0.7

#: decisions.md #94: a strength must still be remembered: FSRS's predicted
#: recall today at least this. Hand-picked, the same line as understanding:
#: reviews come due at 0.9, so a strength stays claimable for a while past
#: its review date, but not months after it was last shown.
RECALL_FLOOR = 0.7


def get_cv_strengths() -> list[CvStrength]:
    """Concepts the learner has shown solid understanding of in tracked
    sessions and still remembers (decisions.md #94: predicted recall today
    at least RECALL_FLOOR), most foundational first. Empty when there's
    nothing to claim yet: the agent should say so rather than write a CV
    line. A concept understood once but faded since isn't listed; the
    agent finds those in get_learning_profile and suggests a review.

    Sorted by vault centrality (decisions.md #37), not job relevance: a job
    can need a niche skill that isn't foundational to this vault, so job
    matching uses get_learning_profile directly instead."""
    profile = get_learning_profile()
    # Any tracked observation counts, mistakes or graded answers: the old
    # `mistake_count > 0` dated from before graded evidence (#44) and left
    # out concepts the learner had only ever answered right.
    strengths = [
        p
        for p in profile
        if p.observation_count > 0
        and p.conceptual_understanding >= STRENGTH_THRESHOLD
        and p.recall_now is not None
        and p.recall_now >= RECALL_FLOOR
    ]
    ranked = [
        CvStrength(
            domain=p.domain,
            concept=p.concept,
            conceptual_understanding=p.conceptual_understanding,
            mistake_count=p.mistake_count,
            recall_now=p.recall_now,
            next_review=p.next_review,
            vault_importance=concept_importance(p.concept),
        )
        for p in strengths
    ]
    return sorted(ranked, key=lambda s: -s.vault_importance)
