from pydantic import BaseModel, ConfigDict


class CvStrength(BaseModel):
    """decisions.md #76: one demonstrated strength, as data. The agent
    writes the CV wording from these (tutor skill, `references/career.md`)."""

    model_config = ConfigDict(frozen=True)

    domain: str
    concept: str
    conceptual_understanding: float
    mistake_count: int
    #: How many vault notes point at the concept (decisions.md #37): a proxy
    #: for how foundational it is. 0 for a concept that isn't a note title.
    vault_importance: int
