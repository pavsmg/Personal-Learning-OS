from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

#: decisions.md #92: where a topic came from: a vault note, the learner's
#: questions, the Study Desk (a draft or an unticked study-log item).
Origin = Literal["vault", "asked", "study-desk"]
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
    #: decisions.md #92 step 3: the vault domains and maps it belongs to,
    #: and the tier that applies (unfiled: no field and no tier of its own).
    fields: list[str] = Field(default_factory=list)
    tier: Literal["priority", "normal", "ignore", "unfiled"] = "unfiled"
    #: decisions.md #92 step 4: "draft" (in the Study Desk, or logged as
    #: created) or "updated" (an existing note the study-notes skill added
    #: to), while its study-log item is unticked; None otherwise.
    study_desk: Literal["draft", "updated"] | None = None
    #: Its place in the study log, oldest first (for the queue's order).
    study_desk_order: int | None = None
    times_asked: int = 0
    last_asked: datetime | None = None
    recent_questions: list[str] = Field(default_factory=list)
    # The concept's memory model (decisions.md #91), when it was ever tested.
    conceptual_understanding: float | None = None
    observation_count: int = 0
    stability_days: float | None = None
    recall_now: float | None = None
    next_review: datetime | None = None
    #: decisions.md #92 step 2: how many items the topic has, and how many are due.
    items: int = 0
    items_due: int = 0


class TrackedItem(BaseModel):
    """An item (one exact fact under a topic, decisions.md #92 step 2) with
    its memory model, computed on read from its reviews."""

    model_config = ConfigDict(frozen=True)

    topic: str
    cue: str
    answer: str
    domain: str | None = None
    #: decisions.md #93: production (meaning -> form) or recognition (form -> meaning).
    direction: Literal["production", "recognition"] = "production"
    context: str = ""
    created_at: datetime
    stage: Stage = "new"
    times_asked: int = 0
    #: Asked or missed after it had once been recalled: it had been learned.
    lapses: int = 0
    last_reviewed: datetime | None = None
    stability_days: float | None = None
    recall_now: float | None = None
    next_review: datetime | None = None
    due: bool = True
    #: It keeps lapsing: more of the same practice won't fix it.
    needs_new_approach: bool = False
    #: decisions.md #93: a recognition item that now holds (review stage)
    #: with no production item for the same form yet: offer to add one.
    offer_production: bool = False


class Priorities(BaseModel):
    """The learner's tiers and per-session limits (decisions.md #92 step 3)."""

    model_config = ConfigDict(frozen=True)

    #: Field (domain, map or topic) -> tier, for the ones not normal.
    tiers: dict[str, Literal["priority", "ignore"]] = Field(default_factory=dict)
    new_topics_per_session: int
    new_items_per_session: int
    #: What a tier can be set on, besides any note title.
    domains: list[str] = Field(default_factory=list)
    maps: list[str] = Field(default_factory=list)


class StudyQueue(BaseModel):
    """What to study next (decisions.md #92 step 3): the tier decides what
    enters, FSRS due-ness orders it, priority fields first."""

    model_config = ConfigDict(frozen=True)

    due_topics: list[Topic] = Field(default_factory=list)
    new_topics: list[Topic] = Field(default_factory=list)
    due_items: list[TrackedItem] = Field(default_factory=list)
    #: Asked about often, outside the learner's fields: worth suggesting.
    suggestions: list[Topic] = Field(default_factory=list)
    new_topics_per_session: int
    new_items_per_session: int
