from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fsrs import Card, Rating
from pydantic import Field

from learning_os.mistakes import store
from learning_os.mistakes.memory import Stage, recall_probability, replay_all, stage, utc
from learning_os.mistakes.pattern_memory import pattern_memory
from learning_os.mistakes.models import (
    Evidence,
    EvidenceReview,
    MasteryEstimate,
    MistakeEntry,
    Pattern,
    PatternKind,
    PatternStatus,
)

# Mirrors sessions/service.py's DEFAULT_DOMAIN -- not imported, since
# sessions already depends on mistakes and importing back would cycle.
UNTRACKED_DOMAIN = "general"

# decisions.md #63: mistake explanations stay short by construction -- a
# one-line misconception summary for personalizing future questions, not
# a transcript fragment. Longer text is truncated on write (old rows are
# grandfathered, never rewritten by migration). decisions.md #85: the
# number is 400 (was 280), stated to the agent in the tool schema, with a
# word-boundary cut only as a backstop.
MAX_EXPLANATION_CHARS = 400

ShortText = Annotated[
    str,
    Field(
        description=(
            f"One or two short sentences, at most {MAX_EXPLANATION_CHARS} characters: what the learner did, "
            "why it's wrong, the right form. Longer text is cut."
        )
    ),
]
OptionalShortText = Annotated[
    str | None,
    Field(description=f"Optional; at most {MAX_EXPLANATION_CHARS} characters. Longer text is cut."),
]


def shorten(text: str, limit: int = MAX_EXPLANATION_CHARS) -> str:
    """decisions.md #85: the backstop for text over the limit -- cut at
    the last word boundary that fits and mark it with an ellipsis, never
    mid-word."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rindex(" ")]
    return cut.rstrip(" ,;:") + "…"

# --- decisions.md #91: concepts are scheduled by FSRS (mistakes/memory.py) ---
#
# Each scoring-eligible observation is one FSRS review. The four graded
# outcomes map onto FSRS's four ratings in the order #44 already ranked
# them, a cleared rule-11 application question being the strongest signal
# this system produces. A mistake is "incorrect".
_RATING_BY_OUTCOME = {
    "incorrect": Rating.Again,
    "partial": Rating.Hard,
    "correct": Rating.Good,
    "correct_with_application": Rating.Easy,
}

# FSRS has no notion of how sure the grader was. An observation whose own
# weight (confidence for a mistake, quality for evidence) is under this is
# a shaky signal whichever way it points, so it counts as Hard: it can't
# push the schedule far either way. Same 0.5 as SHAKY_SETTLED_THRESHOLD.
WEAK_EVIDENCE_WEIGHT = 0.5


@dataclass(frozen=True)
class _Observation:
    """One scoring-eligible unit of evidence, from either table. weight is
    confidence for a mistake row, quality for an evidence row --
    "not_reached" evidence never becomes an _Observation at all (see
    _merge_observations): absence stays absence, decisions.md #44."""

    timestamp: datetime
    outcome: str  # "incorrect" | "partial" | "correct" | "correct_with_application"
    weight: float


def _merge_observations(mistakes: list[MistakeEntry], evidence: list[Evidence]) -> list[_Observation]:
    observations = [_Observation(timestamp=m.timestamp, outcome="incorrect", weight=m.confidence) for m in mistakes]
    observations += [
        _Observation(timestamp=e.timestamp, outcome=e.outcome, weight=e.quality)
        for e in evidence
        if e.outcome != "not_reached"
    ]
    return observations


def save_mistake(
    concept: str,
    explanation: ShortText,
    category: str,
    severity: str,
    confidence: float,
    domain: str,
    related_notes: list[str] | None = None,
    pattern: str | None = None,
    pattern_area: str | None = None,
    session_id: str | None = None,
) -> MistakeEntry:
    """`pattern`: the recurring error pattern this mistake is an instance
    of, if any (decisions.md #81). The mistake is then also recorded as an
    occurrence of that pattern, in `pattern_area` (default: the mistake's
    domain), creating the pattern if it's new. `session_id`: the session
    it happened in, kept on that occurrence (decisions.md #86).

    corrected=False at save time: this records that the tutor flagged and
    explained the mistake, not that the learner has since demonstrated they
    understand it. record_evidence flips it once a later `correct`/
    `correct_with_application` observation is graded for the same concept
    (decisions.md #44 point 6)."""
    entry = MistakeEntry(
        domain=domain,
        concept=concept,
        explanation=shorten(explanation),
        category=category,
        severity=severity,
        timestamp=datetime.now(UTC),
        corrected=False,
        confidence=confidence,
        related_notes=related_notes or [],
    )
    mistake_id = store.insert_mistake(entry)
    if pattern:
        record_pattern(
            area=pattern_area or domain,
            name=pattern,
            example=entry.explanation,
            related_concepts=[concept],
            session_id=session_id,
            _mistake_id=mistake_id,
        )
    return entry


def record_pattern(
    area: str,
    name: str,
    example: ShortText,
    correction: OptionalShortText = None,
    kind: PatternKind | None = None,
    related_concepts: list[str] | None = None,
    session_id: str | None = None,
    source: str = "session",
    _mistake_id: int | None = None,
) -> Pattern:
    """Records one occurrence of a recurring error pattern (decisions.md
    #81), creating the pattern if it's new. `area` is the skill (`english`,
    `linux`, `python`, or a vault domain), `name` a short label for the
    pattern, `example` what actually happened this time. `kind` fills an
    empty kind only; change it with update_pattern. A slip makes the
    pattern active and brings its next check close (decisions.md #89, #90),
    including a slip on a check you set up for it."""
    now = datetime.now(UTC)
    pattern_id = store.upsert_pattern(area, name, source, now, kind=kind, related_concepts=related_concepts)
    store.insert_occurrence(
        pattern_id,
        now,
        shorten(example),
        source,
        correction=shorten(correction or ""),
        session_id=session_id,
        mistake_id=_mistake_id,
    )
    return _one_pattern(area, name)


def check_pattern(
    area: str,
    name: str,
    note: OptionalShortText = None,
    session_id: str | None = None,
    source: str = "session",
) -> Pattern:
    """Records a clean check of a pattern (decisions.md #90): you set up a
    task where the slip could happen (recall from scratch, not
    recognition), and it didn't. `note` says what the check was. A slip on
    the check is an occurrence: record it with record_pattern instead.
    Raises ValueError for an unknown pattern."""
    pattern_id = store.pattern_id(area, name)
    if pattern_id is None:
        raise ValueError(f"No pattern {name!r} in area {area!r}; record it first with record_pattern.")
    store.insert_check(pattern_id, datetime.now(UTC), source, note=shorten(note or ""), session_id=session_id)
    return _one_pattern(area, name)


def update_pattern(
    area: str,
    name: str,
    kind: PatternKind | None = None,
    diagnosis: str | None = None,
    related_concepts: list[str] | None = None,
    kind_confirmed: bool | None = None,
) -> Pattern:
    """`related_concepts`: vault note titles (as the backend returns them)
    the pattern touches; merged into the existing list.

    `kind_confirmed` (decisions.md #95): true once the learner has said
    why it happens ("I know the rule, it's a slip" → habit). A new `kind`
    without it is a guess again, so it resets to false.

    Sets a pattern's kind or diagnosis (decisions.md #81). The status is
    not set by hand: it follows the pattern's slips and clean checks
    (decisions.md #90). Raises ValueError for an unknown pattern."""
    if kind is not None and kind_confirmed is None:
        kind_confirmed = False
    updated = store.update_pattern(
        area,
        name,
        datetime.now(UTC),
        kind=kind,
        diagnosis=diagnosis,
        related_concepts=related_concepts,
        kind_confirmed=kind_confirmed,
    )
    if not updated:
        raise ValueError(f"No pattern {name!r} in area {area!r}; record it first with record_pattern.")
    return _one_pattern(area, name)


def list_patterns(
    area: str | None = None, status: PatternStatus | None = None, due_only: bool = False
) -> list[Pattern]:
    """Recurring error patterns, most recently seen first, optionally for
    one area and/or status. `due_only`: only those due for a check, most
    overdue first (decisions.md #81, #90)."""
    patterns = _with_memory(store.query_patterns(area=area), datetime.now(UTC))
    selected = [p for p in patterns if (status is None or p.status == status) and (not due_only or p.due)]
    if due_only:
        selected.sort(key=lambda p: p.next_check or datetime.min.replace(tzinfo=UTC))
    return selected


def _with_memory(patterns: list[Pattern], now: datetime) -> list[Pattern]:
    """Each pattern with its memory model's fields (decisions.md #90)."""
    slips: dict[tuple[str, str], list[datetime]] = {}
    for occurrence in store.query_occurrences():
        slips.setdefault((occurrence.area.lower(), occurrence.name.lower()), []).append(occurrence.timestamp)
    checks: dict[tuple[str, str], list[datetime]] = {}
    for check in store.query_checks():
        checks.setdefault((check.area.lower(), check.name.lower()), []).append(check.timestamp)
    enriched = []
    for pattern in patterns:
        key = (pattern.area.lower(), pattern.name.lower())
        memory = pattern_memory(slips.get(key, []), checks.get(key, []), pattern.status, now)
        enriched.append(pattern.model_copy(update=vars(memory)))
    return enriched


def _one_pattern(area: str, name: str) -> Pattern:
    return next(p for p in list_patterns(area=area) if p.name.lower() == name.lower())


def search_mistakes(query: str, limit: int = 10) -> list[MistakeEntry]:
    return store.query_mistakes(text=query, limit=limit)


def get_recent_mistakes(domain: str | None = None, limit: int = 10) -> list[MistakeEntry]:
    return store.query_mistakes(domain=domain, limit=limit, order_by_recent=True)


def record_evidence(entries: list[Evidence]) -> dict[str, int]:
    """The single write path for two-sided evidence -- sessions/service.py's
    finish_session calls this once per session, with one entry per planned
    concept (decisions.md #44 point 2). A later correct/correct_with_
    application entry for a concept flips that concept's earlier mistakes
    rows to corrected=True (point 6); not_reached entries are still stored
    (so a planned-but-never-quizzed concept isn't silently dropped) but
    never trigger a correction flip.

    decisions.md #63: delegated to store.save_session_evidence -- one
    transaction per session, idempotent per (session_id, domain, concept)
    with first-write-wins. Returns {"inserted", "corrected"} counts."""
    return store.save_session_evidence(entries)


def record_evidence_review(
    session_id: str,
    concept: str,
    new_outcome: str,
    reason: str,
    domain: str | None = None,
    reviewer: str = "human",
) -> EvidenceReview:
    """Appends a human correction of one graded outcome (decisions.md #63,
    result-only). When the domain is omitted it must resolve to exactly
    one evidence row for (session_id, concept), else ValueError. A
    corrected-to-correct outcome flips matching mistakes to corrected,
    mirroring record_evidence; the original row is never edited."""
    candidates = store.query_evidence(session_id=session_id, concept=concept, domain=domain)
    if domain is None and len({c.domain.lower() for c in candidates}) > 1:
        raise ValueError(
            f"Concept {concept!r} in session {session_id!r} exists in "
            f"multiple domains -- pass --domain explicitly."
        )
    if not candidates:
        raise KeyError(f"No evidence for session={session_id!r} concept={concept!r}")
    target = candidates[0]
    review = EvidenceReview(
        session_id=target.session_id,
        domain=target.domain,
        concept=target.concept,
        previous_outcome=target.outcome,
        new_outcome=new_outcome,  # type: ignore[arg-type] -- validated by pydantic at runtime
        reason=reason,
        reviewer=reviewer,
        timestamp=datetime.now(UTC),
    )
    # If a newer review landed since the caller listed, insert_review
    # raises ValueError (stale) -- but previous_outcome here was just read,
    # so refresh it to the currently effective one first.
    overlay = store.effective_outcomes()
    key = (target.session_id, target.domain.lower(), target.concept.lower())
    if key in overlay:
        review = review.model_copy(update={"previous_outcome": overlay[key][0]})
    store.insert_review(review)
    if review.new_outcome in ("correct", "correct_with_application"):
        store.mark_corrected(review.domain, review.concept, before=review.timestamp)
    return review


def list_observations(
    session_id: str | None = None,
    domain: str | None = None,
) -> list[dict]:
    """Rows for the observations CLI: effective outcome/quality with the
    raw grade alongside whenever a human review overrode it."""
    overlay = store.effective_outcomes()
    rows = []
    for entry in store.query_evidence(session_id=session_id, domain=domain, order_by_recent=True):
        key = (entry.session_id, entry.domain.lower(), entry.concept.lower())
        effective = overlay.get(key)
        rows.append(
            {
                "session_id": entry.session_id,
                "domain": entry.domain,
                "concept": entry.concept,
                "outcome": effective[0] if effective else entry.outcome,
                "quality": effective[1] if effective else entry.quality,
                "graded_outcome": entry.outcome,
                "reviewed": effective is not None,
                "timestamp": entry.timestamp.isoformat(),
            }
        )
    return rows


def _conceptual_understanding(observations: list[_Observation]) -> float:
    """Requires at least one scoring-eligible observation (a mistake, or
    evidence other than "not_reached"). With none, there is nothing for
    this number to say -- callers that can legitimately have no data report
    that absence instead of receiving an invented value (decisions.md #45).
    Internal callers all compute from observations already grouped by
    concept, so they can never hit the empty case; the raise is here to
    keep it that way.

    A weighted average, not a plain one (decisions.md #44): each
    observation's pull on the score is scaled by its own weight
    (confidence for a mistake, quality for evidence), so a low-confidence
    mistake or a low-quality-graded success moves the number less than a
    strong one. This is a real, deliberate change from the old plain
    average even for mistakes-only concepts -- checked against real data
    as part of #44's backfill validation."""
    if not observations:
        raise ValueError("conceptual understanding is undefined with no recorded observations")
    total_weight = sum(o.weight for o in observations)
    if total_weight == 0:
        # Every observation carries zero evidence strength -- fall back to
        # a plain average rather than dividing by zero. Degenerate, but a
        # legal input (confidence/quality of exactly 0.0 is valid).
        return max(0.0, min(1.0, sum(_success_value(o) for o in observations) / len(observations)))
    weighted = sum(_success_value(o) * o.weight for o in observations) / total_weight
    return max(0.0, min(1.0, weighted))


def _success_value(observation: _Observation) -> float:
    if observation.outcome == "incorrect":
        return 1.0 - observation.weight
    if observation.outcome == "partial":
        return 0.5
    return 1.0  # correct, correct_with_application -- capped here, not above 1.0;
    # application's extra rigor earns a bigger *stability* jump instead (see below)


def _rating(observation: _Observation) -> Rating:
    if observation.weight < WEAK_EVIDENCE_WEIGHT:
        return Rating.Hard
    return _RATING_BY_OUTCOME[observation.outcome]


def _concept_cards(observations: list[_Observation]) -> list[Card]:
    """The concept's FSRS card after each observation (decisions.md #91),
    replayed on every call, never cached: mistakes and evidence stay the
    only source of truth. A later success raises stability on top of what
    an earlier failure left, as Anki still remembers a past lapse. Requires
    at least one observation (callers have grouped them by concept)."""
    cards = replay_all((o.timestamp, _rating(o)) for o in observations)
    if not cards:
        raise ValueError("a concept's schedule is undefined with no recorded observations")
    return cards


def _concept_card(observations: list[_Observation]) -> Card:
    return _concept_cards(observations)[-1]


def _overdue_ratio(observations: list[_Observation], now: datetime) -> float:
    """>1 means overdue relative to this concept's own interval, <1 means
    not due yet: days since the last observation over the FSRS interval
    that followed it. days_since is rounded to the nearest whole day so
    several observations saved seconds apart in the same session tie
    instead of getting near-random ratios from wall-clock noise."""
    card = _concept_card(observations)
    interval_days = (card.due - card.last_review).total_seconds() / 86400
    days_since = round((utc(now) - card.last_review).total_seconds() / 86400)
    return days_since / interval_days


def get_learning_profile(domain: str | None = None) -> list[MasteryEstimate]:
    mistakes_by_key: dict[tuple[str, str], list[MistakeEntry]] = {}
    for mistake in store.query_mistakes(domain=domain):
        mistakes_by_key.setdefault((mistake.domain, mistake.concept), []).append(mistake)

    evidence_by_key: dict[tuple[str, str], list[Evidence]] = {}
    # decisions.md #63: scoring always reads the human-reviewed overlay,
    # so a correction takes effect without editing the immutable raw row.
    for entry in store.query_evidence_effective(domain=domain):
        evidence_by_key.setdefault((entry.domain, entry.concept), []).append(entry)

    # dict.fromkeys, not set() union: preserves first-seen order
    # deterministically, which the downstream ratio/understanding tiebreak
    # sorts (recommend_review_scored, _prioritize_by_importance) depend on
    # for reproducible ordering among exact ties.
    now = datetime.now(UTC)
    profile = []
    for key in dict.fromkeys(list(mistakes_by_key) + list(evidence_by_key)):
        domain_key, concept = key
        group_mistakes = mistakes_by_key.get(key, [])
        observations = _merge_observations(group_mistakes, evidence_by_key.get(key, []))
        if not observations:
            # Only not_reached evidence exists for this key -- absence, not
            # a tracked concept (decisions.md #44's resolved open question).
            continue
        cards = _concept_cards(observations)
        card = cards[-1]
        profile.append(
            MasteryEstimate(
                domain=domain_key,
                concept=concept,
                conceptual_understanding=_conceptual_understanding(observations),
                mistake_count=len(group_mistakes),
                observation_count=len(observations),
                stability_days=round(card.stability, 1),
                recall_now=round(recall_probability(card, now), 2),
                next_review=card.due,
                stage=stage(cards),
            )
        )
    return profile


@dataclass(frozen=True)
class ConceptMemory:
    """decisions.md #92: one concept as a topic, across every domain it was
    recorded under (a vault note title names one topic wherever it was
    studied). Computed on read."""

    concept: str
    domains: tuple[str, ...]
    conceptual_understanding: float
    observation_count: int
    stage: Stage
    stability_days: float
    recall_now: float
    next_review: datetime
    last_reviewed: datetime


def concept_memories() -> dict[str, ConceptMemory]:
    """Every concept with scoring-eligible observations, keyed by its
    lowercased name, grouped across domains (decisions.md #92). A concept
    absent here is `new`: nothing has ever tested it."""
    observations: dict[str, list[_Observation]] = {}
    names: dict[str, str] = {}
    domains: dict[str, dict[str, None]] = {}

    def add(concept: str, domain: str, items: list[_Observation]) -> None:
        if not items:
            return
        key = concept.lower()
        names.setdefault(key, concept)
        domains.setdefault(key, {})[domain] = None
        observations.setdefault(key, []).extend(items)

    for mistake in store.query_mistakes():
        add(mistake.concept, mistake.domain, _merge_observations([mistake], []))
    for entry in store.query_evidence_effective():
        add(entry.concept, entry.domain, _merge_observations([], [entry]))

    now = datetime.now(UTC)
    memories = {}
    for key, items in observations.items():
        cards = _concept_cards(items)
        card = cards[-1]
        memories[key] = ConceptMemory(
            concept=names[key],
            domains=tuple(domains[key]),
            conceptual_understanding=_conceptual_understanding(items),
            observation_count=len(items),
            stage=stage(cards),
            stability_days=round(card.stability, 1),
            recall_now=round(recall_probability(card, now), 2),
            next_review=card.due,
            last_reviewed=card.last_review,
        )
    return memories


def estimate_mastery(domain: str, concept: str) -> float | None:
    """None means "no evidence yet" -- nothing scoring-eligible has ever
    been recorded for this concept -- and is deliberately not a score
    (decisions.md #45), now merging both tables (decisions.md #44)."""
    observations = _merge_observations(
        store.query_mistakes(domain=domain, concept=concept),
        store.query_evidence_effective(domain=domain, concept=concept),
    )
    if not observations:
        return None
    return _conceptual_understanding(observations)


def recommend_review_scored(domain: str | None = None) -> list[tuple[str, float]]:
    """Same ranking as recommend_review, with each concept's raw
    _overdue_ratio attached. Groups by concept alone (not domain+concept),
    the same existing quirk get_learning_profile's own grouping doesn't
    share -- preserved as-is, not silently fixed here."""
    mistakes_by_concept: dict[str, list[MistakeEntry]] = {}
    for mistake in store.query_mistakes(domain=domain):
        mistakes_by_concept.setdefault(mistake.concept, []).append(mistake)

    evidence_by_concept: dict[str, list[Evidence]] = {}
    for entry in store.query_evidence_effective(domain=domain):
        evidence_by_concept.setdefault(entry.concept, []).append(entry)

    now = datetime.now(UTC)
    scored = []
    for concept in dict.fromkeys(list(mistakes_by_concept) + list(evidence_by_concept)):
        observations = _merge_observations(mistakes_by_concept.get(concept, []), evidence_by_concept.get(concept, []))
        if not observations:
            continue
        scored.append((concept, _overdue_ratio(observations, now), _conceptual_understanding(observations)))
    scored.sort(key=lambda item: (-item[1], item[2]))
    return [(concept, ratio) for concept, ratio, _ in scored]


def recommend_review(domain: str | None = None) -> list[str]:
    """Ranked by spaced-repetition urgency (`_overdue_ratio`), not just raw
    understanding. Thin wrapper over recommend_review_scored; this
    function's own contract -- list[str], same ordering -- is unchanged."""
    return [concept for concept, _ in recommend_review_scored(domain)]


def recommend_domain(exclude: set[str] | None = None) -> str | None:
    """Which domain has gone longest without any tracked activity of either
    kind. `not_reached` evidence counts here (unlike everywhere scoring
    happens): a session that only produced correct/not_reached grades for a
    domain is still real recent activity for rotation purposes, and
    excluding it would make this re-pick that domain too soon after a real,
    successful session.

    `UNTRACKED_DOMAIN` ("general") is excluded from the rotation whenever
    at least one real domain has tracked activity, same as before #44."""
    mistakes = store.query_mistakes()
    evidence = store.query_evidence()
    if not mistakes and not evidence:
        return None

    last_seen: dict[str, datetime] = {}
    for mistake in mistakes:
        current = last_seen.get(mistake.domain)
        if current is None or mistake.timestamp > current:
            last_seen[mistake.domain] = mistake.timestamp
    for entry in evidence:
        current = last_seen.get(entry.domain)
        if current is None or entry.timestamp > current:
            last_seen[entry.domain] = entry.timestamp

    excluded = {domain.lower() for domain in exclude or ()}
    last_seen = {domain: seen for domain, seen in last_seen.items() if domain.lower() not in excluded}
    if not last_seen:
        return None
    real_domains = {domain: seen for domain, seen in last_seen.items() if domain != UNTRACKED_DOMAIN}
    candidates = real_domains or last_seen
    return min(candidates, key=lambda domain: candidates[domain])
