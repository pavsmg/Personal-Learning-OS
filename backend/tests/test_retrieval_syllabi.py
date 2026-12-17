"""decisions.md #72: study order read from the vault robots' syllabi.

Hand-written fixtures in the syllabus builder's documented format, so these
stay true as the real syllabi change."""

from pathlib import Path

from learning_os.retrieval.syllabi import get_syllabus_index, parse_syllabus

NETWORKING = """---
node: networking
parent: KNOWLEDGE
tier: deep
reviewed: 2026-12-14
basis: sources
provisional: false
children: [Wireless and Mobile Networks]
---
> The `#networking` field. Leaves `linux` to its own syllabus.

Order: CS2023 NC's knowledge-unit order.

## 1. What a network is
- Computer network (nodes, links, hosts) · matches: `Network.md`
- Packet switching · matches: `Networking/packet switching.md`
- Jitter · matches: none
- Network types by scope: LAN, WAN · matches: `LAN.md`, `WAN.md`

## 2. Transport
- TCP · matches: `TCP.md`
- IoT attack surfaces · matches: none (untagged: `IoT.md`, `OT.md`)
- Signals · matches: `Signal (Unix).md` (also see `Kill.md`)
- TCP again, later · matches: `TCP.md`
"""

ROOT = """---
node: KNOWLEDGE
parent: null
tier: root
---
## 1. Computing
- Operating Systems · in vault: `linux` · matches: `LINUX ROADMAP.md`
"""


def _write(vault: Path, pages: dict[str, str], directory: str = ".claude/syllabi") -> None:
    folder = vault / directory
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in pages.items():
        (folder / name).write_text(text, encoding="utf-8")


def test_parse_reads_sections_topics_and_positions_in_file_order():
    syllabus = parse_syllabus(NETWORKING, fallback_node="x")

    assert syllabus is not None
    assert (syllabus.node, syllabus.tier, syllabus.provisional) == ("networking", "deep", False)
    assert [topic.position for topic in syllabus.topics] == list(range(1, 9))
    assert syllabus.topics[0].name == "Computer network (nodes, links, hosts)"
    assert syllabus.topics[0].section == "1. What a network is"
    assert syllabus.topics[4].section == "2. Transport"


def test_matches_are_only_the_leading_backticked_paths():
    topics = parse_syllabus(NETWORKING, fallback_node="x").topics

    assert topics[2].matches == ()  # none
    assert topics[3].matches == ("LAN.md", "WAN.md")
    # Backticks in a trailing parenthesis are hints for the robots, not matches.
    assert topics[5].matches == ()
    # A parenthesis inside a file name is part of the name.
    assert topics[6].matches == ("Signal (Unix).md",)


def test_root_syllabus_is_not_a_learning_order():
    assert parse_syllabus(ROOT, fallback_node="KNOWLEDGE") is None


def test_missing_directory_gives_empty_index(tmp_path):
    index = get_syllabus_index(tmp_path)

    assert index.syllabi == {}
    assert index.placements(tmp_path / "TCP.md", tmp_path) == ()
    assert index.order("networking") == ()


def test_placement_by_path_then_by_title(tmp_path):
    _write(tmp_path, {"networking.md": NETWORKING, "KNOWLEDGE.md": ROOT})
    index = get_syllabus_index(tmp_path)

    assert list(index.syllabi) == ["networking"]
    (placement,) = index.placements(tmp_path / "Networking" / "packet switching.md", tmp_path)
    assert (placement.node, placement.position, placement.total) == ("networking", 2, 8)
    # Moved out of its folder since the syllabus was written: found by title.
    (moved,) = index.placements(tmp_path / "Packet Switching.md", tmp_path)
    assert moved.position == 2


def test_note_matched_twice_in_one_syllabus_keeps_its_first_place(tmp_path):
    _write(tmp_path, {"networking.md": NETWORKING})

    (placement,) = get_syllabus_index(tmp_path).placements(tmp_path / "TCP.md", tmp_path)

    assert placement.position == 5


def test_note_in_two_syllabi_has_a_place_in_each(tmp_path):
    maths = "---\nnode: maths\ntier: deep\nprovisional: true\n---\n## 12. Optimization\n- Gradient descent · matches: `Gradient descent.md`\n"
    ml = "---\nnode: machinelearning\ntier: deep\n---\n## 5. Basics\n- Loss · matches: none\n- Gradient descent · matches: `Gradient descent.md`\n"
    _write(tmp_path, {"maths.md": maths, "machinelearning.md": ml})

    placements = get_syllabus_index(tmp_path).placements(tmp_path / "Gradient descent.md", tmp_path)

    assert {(p.node, p.position, p.provisional) for p in placements} == {
        ("maths", 1, True),
        ("machinelearning", 2, False),
    }


def test_syllabus_dir_follows_the_rules_file(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "vault.toml").write_text('[syllabus]\ndir = "robots/syllabi"\n', encoding="utf-8")
    _write(tmp_path, {"networking.md": NETWORKING}, directory="robots/syllabi")

    assert list(get_syllabus_index(tmp_path).syllabi) == ["networking"]


def test_coverage_counts_topics_and_distinct_notes(tmp_path):
    _write(tmp_path, {"networking.md": NETWORKING})

    coverage = get_syllabus_index(tmp_path).coverage()

    assert (coverage.syllabi, coverage.topics, coverage.matched_topics, coverage.notes) == (1, 8, 6, 6)
