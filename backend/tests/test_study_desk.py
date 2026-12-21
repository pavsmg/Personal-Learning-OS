"""decisions.md #92, step 4: the Study Desk as a source of topics."""

from datetime import UTC, datetime

import pytest

from learning_os.mistakes import Evidence, store
from learning_os.topics import get_topic, list_topics, set_priority, study_queue
from learning_os.topics.study_desk import study_desk_topics

LOG = """---
type: moc
---

Notes created or edited by the study-notes skill and not yet studied.

## 2026-12-03 — networking
- [ ] Created [[Reverse tunnel]] → suggested destination: vault root
- [x] Created [[Done draft]] → suggested destination: vault root
- [ ] Updated [[Pipewire]]: frontmatter, profiles section
- [ ] Updated [[Linux audio|the audio hub]]: Mermaid diagram
- [x] Updated [[Sampling rate]]: table
"""


@pytest.fixture
def vault(tmp_path, monkeypatch):
    desk = tmp_path / "Study Desk"
    desk.mkdir()
    (desk / "_Study log.md").write_text(LOG, encoding="utf-8")
    (desk / "Reverse tunnel.md").write_text("An outbound tunnel.\n\n#networking\n", encoding="utf-8")
    (desk / "Done draft.md").write_text("Answered, not moved yet.\n", encoding="utf-8")
    (tmp_path / "Pipewire.md").write_text("---\ndomain: linux\n---\nA sound server.\n", encoding="utf-8")
    (tmp_path / "Linux audio.md").write_text("The audio stack.\n", encoding="utf-8")
    (tmp_path / "Sampling rate.md").write_text("Samples per second.\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return tmp_path


def test_the_desk_lists_its_drafts_and_unticked_items(vault):
    desk = study_desk_topics()
    assert {e.title: e.kind for e in desk.values()} == {
        "Reverse tunnel": "draft",
        "Done draft": "draft",  # ticked, but still in the folder
        "Pipewire": "updated",
        "Linux audio": "updated",  # the alias is dropped
    }
    assert "sampling rate" not in desk  # ticked and not in the folder


def test_a_desk_topic_has_the_origin_and_stays_new(vault):
    topic = get_topic("reverse tunnel")
    assert topic.origins == ["vault", "study-desk"]
    assert (topic.stage, topic.study_desk) == ("new", "draft")
    assert topic.fields == ["networking"]  # its tag, not the Study Desk folder


def test_a_desk_topic_with_no_field_counts_as_normal(vault):
    assert get_topic("Linux audio").fields == []
    assert get_topic("Linux audio").tier == "normal"
    set_priority("Linux audio", "ignore")
    assert get_topic("Linux audio").tier == "ignore"


def test_desk_topics_are_listed_and_queued_as_new(vault):
    assert {t.title for t in list_topics(origin="study-desk")} == {
        "Reverse tunnel",
        "Done draft",
        "Pipewire",
        "Linux audio",
    }
    set_priority("networking", "priority")
    queue = study_queue()
    assert [t.title for t in queue.new_topics][0] == "Reverse tunnel"
    assert len(queue.new_topics) == 2  # the per-session limit


def test_a_tested_desk_topic_leaves_the_new_queue(vault):
    store.insert_evidence(
        Evidence(
            domain="networking",
            concept="Reverse tunnel",
            timestamp=datetime.now(UTC),
            outcome="correct",
            quality=0.9,
            source="session_grading",
            session_id="s-1",
        )
    )
    topic = get_topic("Reverse tunnel")
    assert topic.stage == "learning"
    assert "study-desk" in topic.origins  # still on the desk until moved or ticked
    assert "Reverse tunnel" not in [t.title for t in study_queue().new_topics]


def test_no_study_desk_means_no_desk_topics(tmp_path, monkeypatch):
    (tmp_path / "Note.md").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    assert study_desk_topics() == {}
    assert get_topic("Note").origins == ["vault"]


def test_desk_drafts_come_before_additions_oldest_first(vault):
    from learning_os.topics import set_session_limits

    set_session_limits(new_topics_per_session=10)
    order = [t.title for t in study_queue().new_topics]
    assert order == ["Reverse tunnel", "Done draft", "Pipewire", "Linux audio"]


def test_a_question_outranks_the_desk(vault):
    from learning_os.topics import record_question

    record_question("Pipewire", "What does Pipewire do?")
    assert study_queue().new_topics[0].title == "Pipewire"

