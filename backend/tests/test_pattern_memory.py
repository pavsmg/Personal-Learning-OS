"""decisions.md #90: an error pattern's memory model (FSRS over its slips
and clean checks), tested on fixed dates."""

from datetime import UTC, datetime, timedelta

from learning_os.mistakes.pattern_memory import (
    NEW_APPROACH_LAPSES,
    RESOLVED_STABILITY_DAYS,
    pattern_memory,
)

T0 = datetime(2026, 1, 1, 18, tzinfo=UTC)


def day(n: float) -> datetime:
    return T0 + timedelta(days=n)


def _checked_on_time(slips, checks_wanted):
    """Clean checks each made on the day the model says is due."""
    checks = []
    for _ in range(checks_wanted):
        memory = pattern_memory(slips, checks, "active", T0)
        checks.append(memory.next_check)
    return checks, pattern_memory(slips, checks, "active", checks[-1])


def test_no_history_is_due_with_the_stored_status():
    memory = pattern_memory([], [], "watching", T0)
    assert (memory.status, memory.due, memory.stability_days) == ("watching", True, None)


def test_before_any_check_the_stored_status_stands_and_a_day_later_it_is_due():
    memory = pattern_memory([day(0)], [], "resolved", day(0.5))
    assert memory.status == "resolved"
    assert not memory.due
    assert pattern_memory([day(0)], [], "resolved", day(1.5)).due


def test_a_second_check_the_same_afternoon_adds_almost_nothing():
    once = pattern_memory([day(0)], [day(1)], "active", day(1))
    twice = pattern_memory([day(0)], [day(1), day(1) + timedelta(hours=2)], "active", day(1))
    assert twice.stability_days - once.stability_days < 0.2


def test_a_check_after_a_longer_gap_counts_for_more():
    soon = pattern_memory([day(0)], [day(1), day(2)], "active", day(2))
    later = pattern_memory([day(0)], [day(1), day(4)], "active", day(4))
    assert later.stability_days > soon.stability_days


def test_spaced_clean_checks_widen_the_gaps_until_resolved():
    checks, memory = _checked_on_time([day(0)], 6)
    gaps = [(b - a).days for a, b in zip(checks, checks[1:])]
    assert gaps == sorted(gaps) and gaps[-1] > gaps[0]
    assert memory.status == "resolved"
    assert memory.stability_days >= RESOLVED_STABILITY_DAYS
    # Never dropped: a resolved pattern still has a next check.
    assert memory.next_check > checks[-1]
    assert pattern_memory([day(0)], checks, "active", memory.next_check).due


def test_two_clean_checks_are_not_enough_to_resolve():
    _, memory = _checked_on_time([day(0)], 2)
    assert memory.status == "watching"


def test_a_pattern_that_slipped_more_is_harder_and_resolves_later():
    _, easy = _checked_on_time([day(0)], 4)
    _, hard = _checked_on_time([day(0), day(0), day(0)], 4)
    assert hard.difficulty > easy.difficulty
    assert hard.stability_days < easy.stability_days


def test_a_slip_after_resolving_cuts_stability_without_zeroing_it():
    checks, resolved = _checked_on_time([day(0)], 6)
    slip = resolved.next_check
    relapsed = pattern_memory([day(0), slip], checks, "active", slip)
    assert relapsed.status == "active"
    assert relapsed.lapses == 1
    assert 1 < relapsed.stability_days < resolved.stability_days
    # Compare: the first slip, with no history behind it.
    assert relapsed.stability_days > pattern_memory([day(0)], [], "active", day(0)).stability_days


def test_repeated_relapses_ask_for_a_new_approach():
    slips, checks = [day(0)], []
    for n in range(NEW_APPROACH_LAPSES):
        checks.append(day(2 * n + 1))
        slips.append(day(2 * n + 2))
    memory = pattern_memory(slips, checks, "active", day(20))
    assert memory.lapses == NEW_APPROACH_LAPSES
    assert memory.needs_new_approach
    assert not pattern_memory(slips[:-1], checks, "active", day(20)).needs_new_approach


def test_naive_timestamps_are_read_as_utc():
    naive = pattern_memory([datetime(2026, 1, 1)], [datetime(2026, 1, 2)], "active", datetime(2026, 1, 2))
    aware = pattern_memory([datetime(2026, 1, 1, tzinfo=UTC)], [datetime(2026, 1, 2, tzinfo=UTC)], "active", T0)
    assert naive.stability_days == aware.stability_days
