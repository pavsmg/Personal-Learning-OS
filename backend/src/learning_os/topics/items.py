"""decisions.md #92, step 2: items, the exact facts under a topic.

An item is cue -> answer (Vim: "delete from the cursor to the end of the
line" -> `D`). Each has its own FSRS card (mistakes/memory.py), replayed
from its reviews on read: "asked" (the learner asked for it, so didn't
know it) and "missed" are Again, "hard" is Hard, "recalled" is Good.

The agent creates an item only after the learner agrees, and never a
near-duplicate of one the topic already has: "vim D", "D key in vim" and
"delete to end of line" are one item."""

import re
from datetime import UTC, datetime

from fsrs import Rating

from learning_os.mistakes import store
from learning_os.mistakes.memory import recall_probability, replay_all, stage, utc
from learning_os.mistakes.models import Item, ItemDirection, ItemOutcome, ItemReview
from learning_os.mistakes.pattern_memory import NEW_APPROACH_LAPSES
from learning_os.mistakes.service import OptionalShortText, record_pattern, shorten
from learning_os.retrieval import get_note
from learning_os.topics.models import TrackedItem
from learning_os.topics.settings import session_limits

_RATING = {"asked": Rating.Again, "missed": Rating.Again, "hard": Rating.Hard, "recalled": Rating.Good}

#: Cues this alike (shared words over all words, after dropping filler
#: words) are taken for the same fact. A stated starting point, not fitted.
SIMILAR_CUE = 0.5
_FILLER = {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "how", "do", "does", "what", "is", "key",
           "you", "i", "with", "from"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w$^-]+", text.lower()) if w not in _FILLER}


def _same_answer(a: str, b: str) -> bool:
    return a.strip().strip("`").lower() == b.strip().strip("`").lower()


def similar_items(topic: str, cue: str, answer: str, direction: ItemDirection = "production") -> list[Item]:
    """The topic's items asked the same way (decisions.md #93) that look
    like the same fact: the same answer, a cue inside the other, or cues
    sharing at least SIMILAR_CUE of their words. A word's recognition and
    production items are two items, not duplicates."""
    new_words = _words(cue)
    found = []
    for item in store.query_items(topic):
        if item.direction != direction:
            continue
        old_words = _words(item.cue)
        union = new_words | old_words
        overlap = len(new_words & old_words) / len(union) if union else 0.0
        contained = cue.lower() in item.cue.lower() or item.cue.lower() in cue.lower()
        if _same_answer(item.answer, answer) or contained or overlap >= SIMILAR_CUE:
            found.append(item)
    return found


def _title(topic: str) -> str:
    note = get_note(topic)
    return note.title if note else topic.strip()


def add_item(
    topic: str,
    cue: str,
    answer: str,
    confirmed_by_learner: bool,
    first_outcome: ItemOutcome = "asked",
    distinct_from_similar: bool = False,
    domain: str | None = None,
    session_id: str | None = None,
    source: str = "conversation",
    direction: ItemDirection = "production",
    context: OptionalShortText = None,
) -> TrackedItem:
    """Starts tracking one exact fact under a topic (decisions.md #92).
    Ask the learner first ("want me to track that?"), and pass
    `confirmed_by_learner=true` only when they said yes. `topic`: the vault
    note's title when there is one. `cue`: what prompts it, as a question
    or description ("delete from the cursor to the end of the line");
    `answer`: the exact fact (`D`). `first_outcome`: how it came up, usually
    "asked". Refuses a near-duplicate of an item the topic already has,
    naming it: review that one instead, or, if the learner confirms it's a
    different fact, call again with `distinct_from_similar=true`. With a
    `session_id`, at most the learner's new-items-per-session limit are
    added in one session (decisions.md #92 step 3). `direction`
    (decisions.md #93): "production" (cue: the meaning or situation,
    answer: the exact form; the default, and the way for a word the learner
    lacked while speaking) or "recognition" (cue: the form, answer: its
    meaning; a word met while reading or dissecting a sentence).
    `context`: the sentence where the learner met it."""
    if not confirmed_by_learner:
        raise ValueError("Ask the learner whether to track this item first; add it only if they agree.")
    if session_id is not None:
        limit = session_limits()["new_items_per_session"]
        if _items_started_in(session_id) >= limit:
            raise ValueError(
                f"This session already added {limit} new items, the learner's limit. Leave the rest for another "
                "session, or the learner can raise it with set_session_limits."
            )
    title = _title(topic)
    cue, answer = shorten(cue.strip(), 200), shorten(answer.strip(), 200)
    if not distinct_from_similar:
        similar = similar_items(title, cue, answer, direction)
        if similar:
            listed = "; ".join(f"{i.cue!r} -> {i.answer!r}" for i in similar)
            raise ValueError(
                f"{title!r} already has a similar item: {listed}. Record a review on it with review_item, or, if "
                "the learner confirms this is a different fact, call add_item again with distinct_from_similar=true."
            )
    now = datetime.now(UTC)
    store.insert_item(
        Item(
            topic=title,
            cue=cue,
            answer=answer,
            domain=domain,
            source=source,
            created_at=now,
            direction=direction,
            context=shorten(context or "", 300),
        )
    )
    store.insert_item_review(
        ItemReview(topic=title, cue=cue, timestamp=now, outcome=first_outcome, source=source, session_id=session_id)
    )
    return _one(title, cue)


def review_item(
    topic: str,
    cue: str,
    outcome: ItemOutcome,
    note: OptionalShortText = None,
    session_id: str | None = None,
    pattern: str | None = None,
    pattern_area: str | None = None,
    source: str = "conversation",
) -> TrackedItem:
    """Records what happened when an item came up: "asked" (the learner
    asked for it), "missed" (tried, wrong), "hard" (right, with effort),
    "recalled" (right). Only from-scratch recall counts as "recalled", not
    recognising it. `cue` is the item's cue as list_items gives it. A miss
    that is also a recurring error pattern can name it in `pattern` (and
    `pattern_area`, default the item's domain or topic): it's then recorded
    as that pattern's occurrence too."""
    title = _title(topic)
    if not store.insert_item_review(
        ItemReview(
            topic=title,
            cue=cue,
            timestamp=datetime.now(UTC),
            outcome=outcome,
            note=shorten(note or ""),
            source=source,
            session_id=session_id,
        )
    ):
        cues = [i.cue for i in store.query_items(title)]
        raise ValueError(f"No item {cue!r} under {title!r}. Its items: {cues or 'none'}. Add it with add_item.")
    item = _one(title, cue)
    if pattern and outcome in ("asked", "missed"):
        record_pattern(
            area=pattern_area or item.domain or title,
            name=pattern,
            example=f"{item.cue} -> {item.answer}" + (f" ({note})" if note else ""),
            session_id=session_id,
            source=source,
        )
    return item


def list_items(topic: str | None = None, due_only: bool = False) -> list[TrackedItem]:
    """Items with their memory model, optionally for one topic, in the
    order they were added; `due_only`: only those due now, most overdue
    first."""
    title = _title(topic) if topic else None
    reviews: dict[tuple[str, str], list[ItemReview]] = {}
    for review in store.query_item_reviews():
        reviews.setdefault((review.topic.lower(), review.cue.lower()), []).append(review)
    now = datetime.now(UTC)
    items = store.query_items(title)
    produced = {(i.topic.lower(), _form(i.answer)) for i in items if i.direction == "production"}
    tracked = [
        _tracked(item, reviews.get((item.topic.lower(), item.cue.lower()), []), now, produced) for item in items
    ]
    if not due_only:
        return tracked
    due = [t for t in tracked if t.due]
    return sorted(due, key=lambda t: t.next_review or datetime.min.replace(tzinfo=UTC))


def _items_started_in(session_id: str) -> int:
    """Items whose first review belongs to this session."""
    first: dict[tuple[str, str], ItemReview] = {}
    for review in store.query_item_reviews():
        first.setdefault((review.topic.lower(), review.cue.lower()), review)
    return sum(1 for review in first.values() if review.session_id == session_id)


def _one(topic: str, cue: str) -> TrackedItem:
    return next(i for i in list_items(topic) if i.cue.lower() == cue.lower())


def _form(text: str) -> str:
    """The form an answer gives, for matching a word's two directions:
    "通学 (つうがく)" and "通学" are the same form."""
    return re.sub(r"\s*[(（].*?[)）]\s*", "", text).strip().strip("`").lower()


def _tracked(
    item: Item, reviews: list[ItemReview], now: datetime, produced: set[tuple[str, str]] = frozenset()
) -> TrackedItem:
    ordered = sorted(reviews, key=lambda r: utc(r.timestamp))
    cards = replay_all((r.timestamp, _RATING[r.outcome]) for r in ordered)
    lapses, learned = 0, False
    for review in ordered:
        if review.outcome in ("hard", "recalled"):
            learned = True
        elif learned:
            lapses += 1
    card = cards[-1] if cards else None
    item_stage = stage(cards)
    return TrackedItem(
        topic=item.topic,
        cue=item.cue,
        answer=item.answer,
        domain=item.domain,
        direction=item.direction,
        context=item.context,
        created_at=item.created_at,
        stage=item_stage,
        times_asked=sum(1 for r in ordered if r.outcome == "asked"),
        lapses=lapses,
        last_reviewed=card.last_review if card else None,
        stability_days=round(card.stability, 1) if card else None,
        recall_now=round(recall_probability(card, now), 2) if card else None,
        next_review=card.due if card else None,
        due=card is None or utc(now) >= card.due,
        needs_new_approach=lapses >= NEW_APPROACH_LAPSES and item_stage != "review",
        offer_production=item.direction == "recognition"
        and item_stage == "review"
        and (item.topic.lower(), _form(item.cue)) not in produced,
    )
