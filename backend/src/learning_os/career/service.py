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


def get_cv_strengths() -> list[CvStrength]:
    """Concepts the learner has shown solid understanding of in tracked
    sessions, most foundational first. Empty when there's nothing to claim
    yet: the agent should say so rather than write a CV line.

    Sorted by vault centrality (decisions.md #37), not job relevance: a job
    can need a niche skill that isn't foundational to this vault, so job
    matching uses get_learning_profile directly instead."""
    profile = get_learning_profile()
    strengths = [p for p in profile if p.mistake_count > 0 and p.conceptual_understanding >= STRENGTH_THRESHOLD]
    ranked = [
        CvStrength(
            domain=p.domain,
            concept=p.concept,
            conceptual_understanding=p.conceptual_understanding,
            mistake_count=p.mistake_count,
            vault_importance=concept_importance(p.concept),
        )
        for p in strengths
    ]
    return sorted(ranked, key=lambda s: -s.vault_importance)
