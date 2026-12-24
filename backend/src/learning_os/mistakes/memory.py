"""decisions.md #90, #91: the one memory model this project uses, FSRS,
for error patterns and concepts alike.

FSRS (the scheduler modern Anki uses, `fsrs` on PyPI) with its published
default parameters, fitted on large collections of Anki review histories:
nothing here is a hand-picked rate. A history of reviews (a time and a
rating each) is replayed in order on read; nothing is stored. What comes
out is a card: stability (days until predicted recall falls to 90%),
difficulty (1 to 10, learned from the history), the last review and the
due date. A review's effect depends on the gap since the previous one: a
success after a long gap raises stability a lot, a second one the same
afternoon almost not at all. Intervals have no ceiling.
"""

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Literal

from fsrs import Card, Rating, Scheduler

#: Days-scale only: no learning steps in minutes (a session reviews a thing
#: once, not over minutes), and no fuzz, so schedules are deterministic and
#: testable. 90% desired retention, FSRS's default.
SCHEDULER = Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False, desired_retention=0.9)


def utc(moment: datetime) -> datetime:
    """FSRS needs aware UTC times; a naive one is read as UTC."""
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def replay_all(reviews: Iterable[tuple[datetime, Rating]]) -> list[Card]:
    """The card after each review, in time order (a stable sort: reviews at
    the same moment keep the order given). Empty with no reviews."""
    ordered = sorted(((utc(moment), rating) for moment, rating in reviews), key=lambda review: review[0])
    cards = []
    card = Card()
    for moment, rating in ordered:
        card, _ = SCHEDULER.review_card(card, rating, moment)
        cards.append(card)
    return cards


def replay(reviews: Iterable[tuple[datetime, Rating]]) -> Card | None:
    """The card after every review. None with no reviews."""
    cards = replay_all(reviews)
    return cards[-1] if cards else None


#: decisions.md #92: Anki calls a card "mature" once its interval reaches
#: 21 days, "young" before. At 90% desired retention FSRS's interval equals
#: its stability, so the same line on stability.
MATURE_STABILITY_DAYS = 21.0

Stage = Literal["new", "learning", "review", "relearning"]


def stage(cards: list[Card]) -> Stage:
    """decisions.md #92: a topic's stage, from the card after each of its
    reviews. FSRS's own state machine can't be read off directly (this
    project schedules in days only, so a card goes straight to its Review
    state), so the four states are defined on stability:

    - new: never reviewed;
    - review: mature now (stability of 21 days or more);
    - relearning: was mature at some point and isn't now (a lapse, until it
      is mature again);
    - learning: everything else: reviewed, never yet mature.

    A first session can't reach review: FSRS's largest first stability, an
    "Easy", is about 8 days, so a correct answer right after being taught
    only ever starts learning."""
    if not cards:
        return "new"
    if cards[-1].stability >= MATURE_STABILITY_DAYS:
        return "review"
    if any(card.stability >= MATURE_STABILITY_DAYS for card in cards[:-1]):
        return "relearning"
    return "learning"


def recall_probability(card: Card, now: datetime) -> float:
    """FSRS's predicted chance of recalling it at `now`: its forgetting curve."""
    return SCHEDULER.get_card_retrievability(card, utc(now))
