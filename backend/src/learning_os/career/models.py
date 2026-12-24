from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CvStrength(BaseModel):
    """decisions.md #76: one demonstrated strength, as data. The agent
    writes the CV wording from these (tutor skill, `references/career.md`)."""

    model_config = ConfigDict(frozen=True)

    domain: str
    concept: str
    conceptual_understanding: float
    mistake_count: int
    #: decisions.md #94: predicted recall today (FSRS), and when it falls
    #: due for review; a strength drops off the list once recall falls
    #: below the floor, until it's shown again.
    recall_now: float
    next_review: datetime | None = None
    #: How many vault notes point at the concept (decisions.md #37): a proxy
    #: for how foundational it is. 0 for a concept that isn't a note title.
    vault_importance: int
