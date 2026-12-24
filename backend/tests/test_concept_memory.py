"""decisions.md #91: concepts are scheduled by FSRS, the same memory model
as error patterns (#90), over their mistakes and graded evidence."""

from datetime import UTC, datetime, timedelta

from fsrs import Rating

from learning_os.mistakes import Evidence, MistakeEntry, get_learning_profile, recommend_review_scored, store
from learning_os.mistakes.service import _concept_card, _Observation, _overdue_ratio, _rating

T0 = datetime(2026, 1, 1, 18, tzinfo=UTC)


def insert_evidence_at(concept: str, domain: str, outcome: str, days_ago: float) -> None:
    store.insert_evidence(
        Evidence(
            domain=domain,
            concept=concept,
            timestamp=datetime.now(UTC) - timedelta(days=days_ago),
            outcome=outcome,
            quality=0.9,
            source="session_grading",
            session_id=f"session-{concept}",
        )
    )


def insert_mistake_at(concept: str, domain: str, confidence: float, days_ago: float) -> None:
    store.insert_mistake(
        MistakeEntry(
            domain=domain,
            concept=concept,
            explanation="x",
            category="conceptual",
            severity="minor",
            timestamp=datetime.now(UTC) - timedelta(days=days_ago),
            corrected=False,
            confidence=confidence,
            related_notes=[],
        )
    )


def obs(days: float, outcome: str, weight: float = 0.9) -> _Observation:
    return _Observation(timestamp=T0 + timedelta(days=days), outcome=outcome, weight=weight)


def test_outcomes_map_to_fsrs_ratings_in_order():
    assert [_rating(obs(0, o)) for o in ("incorrect", "partial", "correct", "correct_with_application")] == [
        Rating.Again,
        Rating.Hard,
        Rating.Good,
        Rating.Easy,
    ]


def test_a_low_certainty_grade_is_hard_whichever_way_it_points():
    assert _rating(obs(0, "incorrect", weight=0.2)) == Rating.Hard
    assert _rating(obs(0, "correct_with_application", weight=0.3)) == Rating.Hard


def test_application_earns_more_stability_than_a_plain_correct():
    plain = _concept_card([obs(0, "correct")])
    applied = _concept_card([obs(0, "correct_with_application")])
    assert applied.stability > plain.stability


def test_a_second_correct_the_same_day_adds_little_one_later_adds_a_lot():
    first = _concept_card([obs(0, "correct")]).stability
    same_day = _concept_card([obs(0, "correct"), obs(0.1, "correct")]).stability
    week_later = _concept_card([obs(0, "correct"), obs(7, "correct")]).stability
    assert same_day - first < week_later - same_day


def test_intervals_have_no_30_day_cap():
    """#44 capped intervals at 30 days; a concept recalled correctly on
    schedule now earns longer gaps."""
    history = [obs(0, "correct_with_application")]
    for _ in range(4):
        card = _concept_card(history)
        history.append(_Observation(card.due, "correct_with_application", 0.9))
    card = _concept_card(history)
    assert (card.due - card.last_review).days > 30


def test_a_mistake_after_success_cuts_stability_without_zeroing_it():
    learned = _concept_card([obs(0, "correct"), obs(5, "correct")])
    lapsed = _concept_card([obs(0, "correct"), obs(5, "correct"), obs(20, "incorrect")])
    fresh_mistake = _concept_card([obs(0, "incorrect")])
    assert fresh_mistake.stability < lapsed.stability < learned.stability


def test_overdue_ratio_is_days_since_over_the_interval():
    card = _concept_card([obs(0, "correct")])
    interval = (card.due - card.last_review).days
    assert _overdue_ratio([obs(0, "correct")], T0 + timedelta(days=interval)) == 1.0
    assert _overdue_ratio([obs(0, "correct")], T0 + timedelta(days=2 * interval)) == 2.0


def test_profile_reports_recall_falling_with_time(tmp_path, monkeypatch):
    """The user's worry: a concept learned long ago must not look as fresh
    as one learned yesterday. conceptual_understanding stays what the
    evidence showed; recall_now follows the forgetting curve."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    insert_evidence_at("Recent", domain="physics", outcome="correct", days_ago=1)
    insert_evidence_at("Long ago", domain="physics", outcome="correct", days_ago=120)

    profile = {m.concept: m for m in get_learning_profile("physics")}

    assert profile["Recent"].conceptual_understanding == profile["Long ago"].conceptual_understanding
    assert profile["Long ago"].recall_now < profile["Recent"].recall_now < 1
    assert profile["Long ago"].next_review < profile["Recent"].next_review
    assert profile["Recent"].stability_days > 0


def test_recommend_review_puts_the_forgotten_concept_first(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    insert_evidence_at("Recent", domain="physics", outcome="correct", days_ago=1)
    insert_evidence_at("Long ago", domain="physics", outcome="correct", days_ago=120)
    insert_mistake_at("Missed yesterday", domain="physics", confidence=0.9, days_ago=1)

    ranked = [concept for concept, _ in recommend_review_scored("physics")]

    assert ranked[0] == "Long ago"
    assert ranked[-1] == "Recent"
