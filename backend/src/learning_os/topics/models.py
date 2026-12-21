from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

#: decisions.md #92: where a topic came from. "study-desk" joins in step 4.
Origin = Literal["vault", "asked"]
Stage = Literal["new", "learning", "review", "relearning"]


class Topic(BaseModel):
    """A topic of study and where it is in its life cycle (decisions.md
    #92). Computed on read from the vault, the questions and the concept's
    mistakes and graded evidence; nothing here is stored."""

    model_config = ConfigDict(frozen=True)

    title: str
    #: A vault note with this title exists (case-insensitive).
    in_vault: bool
    origins: list[Origin] = Field(default_factory=list)
    stage: Stage = "new"
    domains: list[str] = Field(default_factory=list)
    times_asked: int = 0
    last_asked: datetime | None = None
    recent_questions: list[str] = Field(default_factory=list)
    # The concept's memory model (decisions.md #91), when it was ever tested.
    conceptual_understanding: float | None = None
    observation_count: int = 0
    stability_days: float | None = None
    recall_now: float | None = None
    next_review: datetime | None = None
