"""decisions.md #62: the typed-relation reader.

Every test here is built from a hand-written fixture rather than the real
vault, so they stay true when the vault changes. The one real-vault check
lives in the `learning-os-graph` CLI, which is a measurement tool, not a
test.
"""

from pathlib import Path

import pytest

from learning_os.retrieval.models import Note
from learning_os.retrieval.relations import (
    RelationGraph,
    TRANSITIVE,
)


def _note(title: str, frontmatter: dict, links: list[str] | None = None) -> Note:
    return Note(
        title=title,
        path=Path(f"/vault/{title}.md"),
        frontmatter=frontmatter,
        tags=[],
        body=f"body of {title}",
        outgoing_links=links or [],
    )


def _vault(*notes: Note) -> dict[str, Note]:
    return {n.title.lower(): n for n in notes}


@pytest.fixture
def graph() -> RelationGraph:
    """A miniature of the real shape: a hub indexing parts, a prerequisite
    chain three deep, a symmetric pair, and a string-valued `solves`."""
    return RelationGraph.from_notes(
        _vault(
            _note("Hierarchy", {"type": "hub"}, links=["etc", "tmp", "Storage"]),
            _note("etc", {"type": "concept", "part-of": "[[Hierarchy]]",
                          "contrasts-with": "[[tmp]]"}),
            _note("tmp", {"type": "concept", "part-of": "[[Hierarchy]]",
                          "contrasts-with": "[[etc]]"}),
            _note("Filesystem", {"type": "concept", "requires": "[[Storage]]"}),
            _note("Btrfs", {"type": "concept", "requires": ["[[Filesystem]]", "[[CoW]]"]}),
            _note("CoW", {"type": "concept", "requires": "[[Block]]"}),
            _note("Block", {"type": "concept"}),
            _note("Storage", {"type": "concept"}),
            _note("sudo", {"type": "concept",
                           "solves": "root is too dangerous for daily use"}),
        )
    )


class TestParsing:
    def test_reads_types_and_edges(self, graph):
        assert graph.node_type("hierarchy") == "hub"
        assert graph.node_type("etc") == "concept"
        assert graph.targets("btrfs", "requires") == ["filesystem", "cow"]

    def test_untyped_notes_are_not_in_the_typed_layer(self):
        g = RelationGraph.from_notes(_vault(_note("Plain", {"domain": "linux"})))
        assert not g.is_typed("plain")
        assert g.coverage().typed_notes == 0
        assert g.coverage().total_notes == 1

    def test_string_value_is_an_annotation_not_an_edge(self, graph):
        assert graph.targets("sudo", "solves") == []
        assert graph.annotations_for("sudo", "solves") == [
            "root is too dangerous for daily use"
        ]

    def test_dangling_relation_target_is_recorded_not_silently_dropped(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "requires": "[[Nope]]"}))
        )
        assert g.targets("a", "requires") == []
        assert g.dangling == [("a", "requires", "Nope")]

    def test_unknown_relation_name_is_reported(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "sort-of-like": "[[B]]"}),
                   _note("B", {"type": "concept"}))
        )
        assert g.vocabulary_violations()["unknown-relation"] == ["a: sort-of-like"]

    def test_alias_and_heading_are_stripped_from_targets(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "requires": "[[B|the B note]]"}),
                   _note("B", {"type": "concept"}))
        )
        assert g.targets("a", "requires") == ["b"]

    def test_note_metadata_is_not_mistaken_for_a_relation(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "domain": "linux", "status": "stub"}))
        )
        assert g.vocabulary_violations() == {}


class TestTraversal:
    def test_transitive_relation_is_closed(self, graph):
        # Btrfs requires Filesystem requires Storage, and CoW requires Block.
        assert graph.closure("btrfs", "requires") == ["block", "cow", "filesystem", "storage"]

    def test_non_transitive_relation_is_not_chained(self, graph):
        # etc contrasts-with tmp, tmp contrasts-with etc. Chaining would
        # make every contrast of a contrast look asserted.
        assert graph.closure("etc", "contrasts-with") == ["tmp"]

    def test_part_of_is_not_transitive(self):
        """Winston et al. 1987: finger part-of hand, hand part-of musician,
        finger NOT part-of musician."""
        g = RelationGraph.from_notes(
            _vault(
                _note("finger", {"type": "concept", "part-of": "[[hand]]"}),
                _note("hand", {"type": "concept", "part-of": "[[musician]]"}),
                _note("musician", {"type": "concept"}),
            )
        )
        assert g.closure("finger", "part-of") == ["hand"]
        assert "musician" not in g.closure("finger", "part-of")

    def test_unknown_relation_raises(self, graph):
        with pytest.raises(ValueError, match="unknown relation"):
            graph.closure("etc", "vaguely-about")

    def test_closure_terminates_on_a_cycle_and_excludes_self(self):
        """The vault's requires graph is a DAG, but a future authoring
        mistake must not hang the reader -- and a note is never its own
        prerequisite, so the starting note stays out of its own closure."""
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "requires": "[[B]]"}),
                   _note("B", {"type": "concept", "requires": "[[A]]"}))
        )
        assert g.closure("a", "requires") == ["b"]

    def test_inverse_is_computed_not_stored(self, graph):
        assert graph.inverse("hierarchy", "part-of") == ["etc", "tmp"]


class TestCycles:
    def test_acyclic_requires_reports_no_cycle(self, graph):
        assert graph.has_cycle("requires") == []

    def test_cycle_is_found_and_reported_as_a_path(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "requires": "[[B]]"}),
                   _note("B", {"type": "concept", "requires": "[[A]]"}))
        )
        assert g.has_cycle("requires") != []


class TestStudyOrder:
    def test_nothing_precedes_its_prerequisites(self, graph):
        order = graph.study_order()
        position = {title: i for i, title in enumerate(order)}
        assert position["storage"] < position["filesystem"]
        assert position["filesystem"] < position["btrfs"]
        assert position["block"] < position["cow"]
        assert position["cow"] < position["btrfs"]

    def test_every_typed_note_appears_exactly_once(self, graph):
        order = graph.study_order()
        assert sorted(order) == sorted(graph.node_types)
        assert len(order) == len(set(order))

    def test_an_untyped_prerequisite_still_constrains_the_order(self):
        """A typed note may require an untyped one -- 6% coverage
        guarantees it. Dropping that target would produce an order that
        violates a prerequisite the author actually wrote."""
        g = RelationGraph.from_notes(
            _vault(
                _note("Shell", {"type": "concept", "requires": "[[Kernel]]"}),
                _note("Kernel", {}),  # untyped
            )
        )
        order = g.study_order()
        assert order == ["kernel", "shell"]


class TestFoundationalRanking:
    def test_ranks_by_how_many_notes_transitively_require_a_concept(self, graph):
        ranked, _ = graph.foundational(limit=10)
        scores = {r.title: r.score for r in ranked}
        # Storage is required by Filesystem and (through it) Btrfs.
        assert scores["storage"] == 2
        assert scores["filesystem"] == 1
        assert ranked[0].basis == "requires-depth"

    def test_an_index_hub_scores_zero_however_much_points_at_it(self, graph):
        """The whole point: `Hierarchy` is linked by everything in its
        chapter and is a prerequisite for nothing."""
        ranked, _ = graph.foundational(limit=50)
        assert "hierarchy" not in {r.title for r in ranked}

    def test_ranking_reports_its_own_coverage(self, graph):
        _, coverage = graph.foundational()
        assert coverage.typed_notes == 9
        assert coverage.total_notes == 9
        assert "9 of 9 notes typed" in coverage.describe()

    def test_coverage_is_honest_when_most_of_the_vault_is_untyped(self):
        notes = _vault(
            _note("Typed", {"type": "concept", "requires": "[[Base]]"}),
            _note("Base", {"type": "concept"}),
            *[_note(f"Plain{i}", {}) for i in range(8)],
        )
        g = RelationGraph.from_notes(notes)
        _, coverage = g.foundational()
        assert coverage.typed_notes == 2
        assert coverage.total_notes == 10
        assert coverage.fraction == pytest.approx(0.2)


class TestDiscountedBacklinks:
    def test_links_from_an_index_note_do_not_count(self, graph):
        notes = _vault(
            _note("Hierarchy", {"type": "hub"}, links=["etc", "tmp"]),
            _note("etc", {"type": "concept"}, links=["tmp"]),
            _note("tmp", {"type": "concept"}),
        )
        g = RelationGraph.from_notes(notes)
        ranked = g.discounted_backlinks(notes, limit=10)
        scores = {r.title: r.score for r in ranked}
        # tmp is linked by the hub and by etc; only etc's link counts.
        assert scores["tmp"] == 1
        assert "etc" not in scores  # its only inbound link was the hub's

    def test_covers_untyped_notes_too(self):
        notes = _vault(
            _note("Plain", {}, links=["Target"]),
            _note("Target", {}),
        )
        g = RelationGraph.from_notes(notes)
        ranked = g.discounted_backlinks(notes, limit=10)
        assert {r.title: r.score for r in ranked} == {"target": 1}
        assert ranked[0].basis == "discounted-backlinks"


class TestVocabularyViolations:
    def test_one_sided_symmetric_relation_is_caught(self):
        g = RelationGraph.from_notes(
            _vault(_note("A", {"type": "concept", "contrasts-with": "[[B]]"}),
                   _note("B", {"type": "concept"}))
        )
        assert g.vocabulary_violations()["asymmetric"] == ["a --contrasts-with--> b"]

    def test_a_correctly_written_pair_is_clean(self, graph):
        assert "asymmetric" not in graph.vocabulary_violations()


def test_transitive_set_excludes_the_relations_that_must_not_chain():
    """Guards the property the rest of this module depends on."""
    for relation in ("part-of", "contrasts-with", "causes", "enables", "instance-of"):
        assert relation not in TRANSITIVE
