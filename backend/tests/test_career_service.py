"""decisions.md #76: career tools return data; the agent writes the prose."""

from learning_os.career.service import get_cv_strengths
from learning_os.mistakes.service import save_mistake


def set_env(monkeypatch, tmp_path):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))


def write_vault(tmp_path, files: dict[str, str]):
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")


def slip(concept: str, confidence: float, domain: str = "classical-ml") -> None:
    save_mistake(
        concept=concept,
        explanation="slip",
        category="conceptual",
        severity="minor",
        confidence=confidence,
        domain=domain,
    )


def test_nothing_tracked_means_no_strengths(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)

    assert get_cv_strengths() == []


def test_weak_concepts_are_not_strengths(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)
    slip("Gradient descent", confidence=0.9)  # conceptual_understanding 0.1

    assert get_cv_strengths() == []


def test_a_strength_carries_its_evidence(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)
    slip("Gradient descent", confidence=0.1)  # conceptual_understanding 0.9

    [strength] = get_cv_strengths()

    assert (strength.domain, strength.concept, strength.mistake_count) == ("classical-ml", "Gradient descent", 1)
    assert strength.conceptual_understanding >= 0.7


def test_strengths_are_sorted_by_vault_importance(tmp_path, monkeypatch):
    write_vault(
        tmp_path,
        {
            "Hub.md": "central concept.",
            "A.md": "builds on [[Hub]].",
            "B.md": "also builds on [[Hub]].",
            "Leaf.md": "isolated concept, nothing links to it.",
        },
    )
    set_env(monkeypatch, tmp_path)
    # Inserted Leaf first, so a passing test proves the sort reorders them.
    slip("Leaf", confidence=0.1)
    slip("Hub", confidence=0.1)

    assert [(s.concept, s.vault_importance) for s in get_cv_strengths()] == [("Hub", 2), ("Leaf", 0)]


# --- decisions.md #94: a strength must still be remembered ---------------------


def _answered(concept, days_ago, outcome="correct", domain="classical-ml"):
    from datetime import UTC, datetime, timedelta

    from learning_os.mistakes import Evidence, store

    store.insert_evidence(
        Evidence(
            domain=domain,
            concept=concept,
            timestamp=datetime.now(UTC) - timedelta(days=days_ago),
            outcome=outcome,
            quality=0.9,
            source="session_grading",
            session_id=f"s-{concept}-{days_ago}",
        )
    )


def test_a_concept_only_ever_answered_right_is_a_strength(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)
    _answered("Backpropagation", days_ago=1)

    [strength] = get_cv_strengths()

    assert (strength.concept, strength.mistake_count) == ("Backpropagation", 0)
    assert strength.recall_now >= 0.7
    assert strength.next_review is not None


def test_a_faded_strength_is_not_claimed(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)
    _answered("Backpropagation", days_ago=120)  # right once, four months ago

    from learning_os.mistakes import get_learning_profile

    [profile] = get_learning_profile()
    assert profile.conceptual_understanding >= 0.7  # understood back then
    assert profile.recall_now < 0.7  # but likely forgotten now
    assert get_cv_strengths() == []


def test_a_lasting_strength_survives_a_long_gap(tmp_path, monkeypatch):
    set_env(monkeypatch, tmp_path)
    for days_ago in (200, 150, 90):
        _answered("Backpropagation", days_ago=days_ago, outcome="correct_with_application")
    _answered("Backpropagation", days_ago=20, outcome="correct_with_application")

    [strength] = get_cv_strengths()
    assert strength.recall_now >= 0.7
