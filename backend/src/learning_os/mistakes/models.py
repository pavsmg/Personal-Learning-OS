from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MistakeEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    domain: str = Field(min_length=1)
    concept: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    category: str = Field(min_length=1)
    severity: str = Field(min_length=1)
    timestamp: datetime
    corrected: bool
    # decisions.md #63: confidence is the observer's certainty (0-1), not
    # the size of the knowledge gap -- enforced here, not just documented.
    confidence: float = Field(ge=0.0, le=1.0)
    related_notes: list[str]


# decisions.md #44: the two-sided counterpart to MistakeEntry. Written by
# sessions/grading.py's end-of-session pass, never per-turn -- see that
# module for why. "not_reached" is a real, written outcome (a planned
# concept the session never actually quizzed), not an omission; it is
# excluded from scoring everywhere it's read (mistakes/service.py), so
# discussion without a recall check still can't masquerade as evidence.
EvidenceOutcome = Literal["not_reached", "incorrect", "partial", "correct", "correct_with_application"]


class Evidence(BaseModel):
    model_config = ConfigDict(frozen=True)

    domain: str = Field(min_length=1)
    concept: str = Field(min_length=1)
    timestamp: datetime
    outcome: EvidenceOutcome
    # decisions.md #63: quality is the grader's certainty in this grade
    # (0-1), enforced here so an out-of-range value fails fast at the
    # write path instead of silently skewing scheduling math.
    quality: float = Field(ge=0.0, le=1.0)
    source: str = Field(min_length=1)
    session_id: str = Field(min_length=1)


class EvidenceReview(BaseModel):
    """decisions.md #63: an immutable human correction of one evidence
    row's outcome. The original row is never edited or deleted -- reviews
    form their own append-only history and the latest one wins for
    scoring. Result-only by design: concept/domain attribution stays as
    the grader wrote it."""

    model_config = ConfigDict(frozen=True)

    session_id: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    concept: str = Field(min_length=1)
    previous_outcome: EvidenceOutcome
    new_outcome: EvidenceOutcome
    reason: str = Field(min_length=1)
    reviewer: str = Field(min_length=1, default="human")
    timestamp: datetime


class MasteryEstimate(BaseModel):
    model_config = ConfigDict(frozen=True)

    domain: str
    concept: str
    conceptual_understanding: float
    # mistake_count keeps its original, narrower meaning: mistakes-table
    # rows only. observation_count is the new two-sided total (mistakes +
    # scoring-eligible evidence) -- additive, so nothing reading
    # mistake_count today silently changes meaning underneath it.
    mistake_count: int
    observation_count: int
    # decisions.md #91: the concept's FSRS memory model, computed on read.
    # conceptual_understanding says what the evidence showed; these say how
    # well it should still be remembered now, which falls with time.
    stability_days: float | None = None
    #: Predicted chance (0-1) of recalling it today, on FSRS's forgetting curve.
    recall_now: float | None = None
    next_review: datetime | None = None
    #: decisions.md #92: new / learning / review / relearning, from the same
    #: FSRS history (mistakes/memory.py's `stage`).
    stage: Literal["new", "learning", "review", "relearning"] | None = None


# decisions.md #81: error patterns. The kind says *why* a mistake keeps
# happening, which decides the response (re-teach, nudge, contrast,
# practise); None until the evidence shows it.
PatternKind = Literal["knowledge", "habit", "transfer", "fluency"]
PatternStatus = Literal["active", "watching", "resolved"]


class PatternOccurrence(BaseModel):
    model_config = ConfigDict(frozen=True)

    area: str = Field(min_length=1)
    name: str = Field(min_length=1)
    timestamp: datetime
    example: str = Field(min_length=1)
    correction: str = ""
    source: str = Field(min_length=1)
    session_id: str | None = None
    #: The `mistakes` row this occurrence is, when it was saved through
    #: save_mistake(pattern=...).
    mistake_id: int | None = None


class Question(BaseModel):
    """decisions.md #92: a question the learner asked that shows a topic
    they don't know yet ("what is X?", "how does X work?"). `topic` is the
    vault note's title when there is one, else a short name for it."""

    model_config = ConfigDict(frozen=True)

    topic: str = Field(min_length=1)
    question: str = Field(min_length=1)
    timestamp: datetime
    domain: str | None = None
    source: str = Field(min_length=1)
    session_id: str | None = None


#: decisions.md #92 step 2: what happened when an item came up. "asked":
#: the learner asked for it (didn't know it); "missed": tried and got it
#: wrong; "hard": got it, with effort; "recalled": got it.
ItemOutcome = Literal["asked", "missed", "hard", "recalled"]


#: decisions.md #93: which way an item is asked. production: from the
#: meaning or situation to the exact form (say the word, type the key);
#: recognition: from the form to its meaning (read 通学, know what it is).
ItemDirection = Literal["production", "recognition"]


class Item(BaseModel):
    """One exact fact under a topic, as cue -> answer (decisions.md #92):
    Vim, "delete from the cursor to the end of the line" -> `D`."""

    model_config = ConfigDict(frozen=True)

    topic: str = Field(min_length=1)
    cue: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    domain: str | None = None
    direction: ItemDirection = "production"
    #: Where the learner met it (decisions.md #93): the sentence a word came from.
    context: str = ""
    source: str = Field(min_length=1)
    created_at: datetime


class ItemReview(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: str = Field(min_length=1)
    cue: str = Field(min_length=1)
    timestamp: datetime
    outcome: ItemOutcome
    note: str = ""
    source: str = Field(min_length=1)
    session_id: str | None = None


class PatternCheck(BaseModel):
    """decisions.md #90: a deliberate check of a pattern that came out
    clean: the tutor set up a task where the slip could happen, and it
    didn't. A check where it did happen is an occurrence instead."""

    model_config = ConfigDict(frozen=True)

    area: str = Field(min_length=1)
    name: str = Field(min_length=1)
    timestamp: datetime
    note: str = ""
    source: str = Field(min_length=1)
    session_id: str | None = None


class Pattern(BaseModel):
    """A recurring error pattern (decisions.md #81). times_seen, last_seen
    and recent_examples are computed from its occurrences; the fields from
    clean_checks on come from its memory model (decisions.md #90), computed
    on read from its occurrences and clean checks, never stored."""

    model_config = ConfigDict(frozen=True)

    area: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: PatternKind | None = None
    #: decisions.md #95: the learner confirmed the kind (asked at the end of
    #: a session); otherwise it's the tutor's or an import's guess.
    kind_confirmed: bool = False
    status: PatternStatus = "active"
    diagnosis: str = ""
    related_concepts: list[str] = Field(default_factory=list)
    source: str = Field(min_length=1)
    created_at: datetime
    updated_at: datetime
    times_seen: int = 0
    last_seen: datetime | None = None
    recent_examples: list[str] = Field(default_factory=list)
    clean_checks: int = 0
    last_checked: datetime | None = None
    #: Slips after the first clean check: the pattern had looked fixed.
    lapses: int = 0
    #: Days until the chance of avoiding the slip falls to 90%.
    stability_days: float | None = None
    #: FSRS difficulty, 1 (easy) to 10 (hard), learned from its history.
    difficulty: float | None = None
    next_check: datetime | None = None
    due: bool = False
    #: It keeps relapsing: more of the same practice won't fix it.
    needs_new_approach: bool = False
