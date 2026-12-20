"""decisions.md #90: an error pattern's memory model.

A pattern's history is a list of reviews: each occurrence is a slip
(FSRS "Again"), each clean check a success ("Good"). Replaying them
through FSRS gives the pattern's stability (days until the chance of
avoiding the slip falls to 90%), its difficulty (learned from its own
history: a pattern that slipped often grows more slowly) and when it
should next be checked. This replaces counting clean sessions:

- a clean check soon after the last one adds almost nothing, and one after
  a long gap, when the slip was likelier, adds a lot (retrievability
  enters FSRS's stability gain), so two clean checks in one afternoon are
  not two weeks' worth of evidence;
- the gap to the next check grows with stability, without a ceiling, so a
  pattern is never dropped: even a resolved one comes back for a check
  every few months;
- a slip cuts stability without zeroing it (FSRS's post-lapse stability),
  matching the finding that relearning is faster than first learning.

The parameters are FSRS's published defaults, fitted on large collections
of Anki review histories, not chosen here. The few numbers that are this
project's own (RESOLVED_STABILITY_DAYS, NEW_APPROACH_LAPSES) only name
states for display; they don't decide when checks happen.

Computed on read, never stored, like a concept's schedule.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from fsrs import Card, Rating, Scheduler

from learning_os.mistakes.models import PatternStatus

#: Days-scale only: no learning steps in minutes (a pattern is checked
#: once per session at most), and no fuzz, so the schedule is
#: deterministic and testable.
SCHEDULER = Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False, desired_retention=0.9)

#: A pattern whose slip-free stretch is predicted to last this long is
#: called resolved. A label, not a gate: checks still come, further apart.
RESOLVED_STABILITY_DAYS = 90.0

#: Slips after it had first been checked clean. Anki flags a card that
#: keeps failing as a "leech" (default 8 lapses; common advice 4 to 8):
#: more of the same practice won't fix it. Patterns are checked at most
#: once a session, so the low end.
NEW_APPROACH_LAPSES = 4


@dataclass(frozen=True)
class PatternMemory:
    status: PatternStatus
    clean_checks: int
    last_checked: datetime | None
    lapses: int
    stability_days: float | None
    difficulty: float | None
    next_check: datetime | None
    due: bool
    needs_new_approach: bool


def _utc(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def pattern_memory(
    slips: list[datetime], clean_checks: list[datetime], stored_status: PatternStatus, now: datetime
) -> PatternMemory:
    """The memory model of one pattern, from the times it slipped and the
    times it was checked clean.

    Until its first clean check, the stored status stands (an import's
    status from the labs, or active after a slip, decisions.md #89): there
    is no evidence for the model to rest on yet. It is due as soon as a day
    has passed since the last slip, so an imported watching or resolved
    pattern gets verified at the next session that can test it."""
    now = _utc(now)
    # Same timestamp: the slip first, so a check recorded with it counts after.
    events = sorted([(_utc(t), 0) for t in slips] + [(_utc(t), 1) for t in clean_checks])
    if not events:
        return PatternMemory(stored_status, 0, None, 0, None, None, None, True, False)

    card = Card()
    lapses = 0
    checked = False
    for moment, clean in events:
        if clean:
            checked = True
        elif checked:
            lapses += 1
        card, _ = SCHEDULER.review_card(card, Rating.Good if clean else Rating.Again, moment)

    last_is_slip = events[-1][1] == 0
    if not clean_checks:
        status = stored_status
    elif last_is_slip:
        status = "active"
    elif card.stability >= RESOLVED_STABILITY_DAYS:
        status = "resolved"
    else:
        status = "watching"
    return PatternMemory(
        status=status,
        clean_checks=len(clean_checks),
        last_checked=max((_utc(t) for t in clean_checks), default=None),
        lapses=lapses,
        stability_days=round(card.stability, 1),
        difficulty=round(card.difficulty, 1),
        next_check=card.due,
        due=now >= card.due,
        needs_new_approach=lapses >= NEW_APPROACH_LAPSES and status != "resolved",
    )
