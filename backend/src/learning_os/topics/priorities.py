"""decisions.md #92, step 3: the learner's priorities and study settings,
and the queue they shape."""

from datetime import UTC, datetime
from typing import Literal

from learning_os.mistakes import store
from learning_os.topics.fields import check_field, vault_fields
from learning_os.topics.items import list_items
from learning_os.topics.models import Priorities, StudyQueue, Topic
from learning_os.topics.service import list_topics
from learning_os.topics.settings import session_limits

MAX_LIMIT = 50

#: An off-interest topic asked about this often is worth suggesting as a
#: field. Hand-picked.
SUGGEST_AFTER_ASKS = 3

#: The queue lists at most this many due items; the rest stay due.
QUEUE_ITEMS = 10

_TIER_RANK = {"priority": 0, "normal": 1}


def set_priority(field: str, tier: Literal["priority", "normal", "ignore"]) -> Priorities:
    """Sets how much a field matters to the learner (decisions.md #92):
    `priority` (studied first), `normal` (the default) or `ignore` (kept
    out of the queue; questions on it are still recorded, quietly).
    `field`: a vault domain (`linux`), a vault map (`Linux Kernel`), or one
    topic (a note title like `VIM`). The finer choice wins: a topic's own
    tier over its map's, a map's over its domain's."""
    store.set_priority(check_field(field), tier, datetime.now(UTC))
    return list_priorities()


def set_session_limits(
    new_topics_per_session: int | None = None, new_items_per_session: int | None = None
) -> Priorities:
    """How much new material a session may bring: new topics planned, new
    items added (decisions.md #92). Starting values 2 and 5."""
    for key, value in (("new_topics_per_session", new_topics_per_session),
                       ("new_items_per_session", new_items_per_session)):
        if value is None:
            continue
        if not 0 <= value <= MAX_LIMIT:
            raise ValueError(f"{key} must be between 0 and {MAX_LIMIT}.")
        store.set_study_setting(key, value, datetime.now(UTC))
    return list_priorities()


def list_priorities() -> Priorities:
    """The learner's tiers (only those not normal), the per-session limits,
    and the vault's domains and maps a tier can be set on."""
    known = vault_fields()
    limits = session_limits()
    return Priorities(
        tiers=store.query_priorities(),
        new_topics_per_session=limits["new_topics_per_session"],
        new_items_per_session=limits["new_items_per_session"],
        domains=sorted(known.domains),
        maps=sorted(known.maps),
    )


def study_queue() -> StudyQueue:
    """What to study next (decisions.md #92): topics due for review, new
    topics the learner asked about or has on the Study Desk (up to the
    per-session limit; most asked first, then Study Desk drafts before
    additions to existing notes, oldest first), due
    items, in priority fields first, then normal ones; ignored and
    unfiled topics stay out. `suggestions`: topics asked about at least 3
    times that sit outside the learner's fields: worth asking whether to
    make them a priority (or, with no note, to capture them with
    /study-notes)."""
    now = datetime.now(UTC)
    limits = session_limits()
    topics = list_topics()
    wanted = [t for t in topics if t.tier in _TIER_RANK]

    def overdue(topic: Topic) -> float:
        return (now - topic.next_review).total_seconds() if topic.next_review else 0.0

    due_topics = sorted(
        (t for t in wanted if t.stage != "new" and t.next_review and t.next_review <= now),
        key=lambda t: (_TIER_RANK[t.tier], -overdue(t)),
    )
    new_topics = sorted(
        (t for t in wanted if t.stage == "new" and ("asked" in t.origins or "study-desk" in t.origins)),
        key=lambda t: (
            _TIER_RANK[t.tier],
            -t.times_asked,
            -(t.last_asked.timestamp() if t.last_asked else 0.0),
            # Study Desk: new drafts before additions to existing notes,
            # oldest log entry first.
            t.study_desk != "draft",
            t.study_desk_order if t.study_desk_order is not None else 0,
        ),
    )[: limits["new_topics_per_session"]]

    tiers = {t.title.lower(): t.tier for t in topics}
    due_items = sorted(
        (i for i in list_items(due_only=True) if tiers.get(i.topic.lower()) in _TIER_RANK),
        key=lambda i: (_TIER_RANK[tiers[i.topic.lower()]], i.next_review or now),
    )[:QUEUE_ITEMS]

    suggestions = [t for t in topics if t.tier in ("ignore", "unfiled") and t.times_asked >= SUGGEST_AFTER_ASKS]
    return StudyQueue(
        due_topics=due_topics,
        new_topics=new_topics,
        due_items=due_items,
        suggestions=suggestions,
        new_topics_per_session=limits["new_topics_per_session"],
        new_items_per_session=limits["new_items_per_session"],
    )
