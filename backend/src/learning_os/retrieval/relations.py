"""decisions.md #62: reading the vault's typed relation layer.

Notes in the vault declare a `type:` and name their relations in
frontmatter, using the closed vocabulary specified in the vault's own
`Knowledge graph relations.md`. That note is the authority for what each
name means; this module only has to read them correctly.

Three properties of that vocabulary drive every design choice here:

1. `requires` is transitive and cycle-free, so following it gives
   prerequisite *depth* rather than link volume. That is the replacement
   for raw in-degree (#37's unresolved tradeoff).
2. Most relations are NOT transitive -- `part-of` above all (Winston,
   Chaffin & Herrmann 1987: a finger is part of a hand, a hand is part of
   a musician, a finger is not part of a musician). Chaining one invents
   claims nobody asserted, so traversal here is relation-aware by
   construction and refuses to close a non-transitive relation.
3. A `moc`/`hub` note's out-links are an index, not dependencies, so they
   must be discounted when scoring what other notes point at.

Coverage is partial and will stay partial for a long time. Every ranking
this module returns therefore reports the population it was computed over,
rather than letting a caller mistake "ranked over a tenth of the vault"
for "ranked over the vault".
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable

from learning_os.retrieval.models import Note

# --- the vocabulary, mirrored from the vault's `Knowledge graph relations.md` ---

NODE_TYPES: frozenset[str] = frozenset({"moc", "hub", "concept", "process", "reference"})

#: Node types whose out-links are an index rather than a dependency.
INDEX_TYPES: frozenset[str] = frozenset({"moc", "hub"})

#: Relations safe to follow transitively. Everything else in RELATIONS is
#: not, and `closure()` refuses to chain those rather than silently
#: producing edges the author never wrote.
TRANSITIVE: frozenset[str] = frozenset(
    {"kind-of", "requires", "generalizes", "derived-from", "assumes", "supersedes", "precedes"}
)

#: Symmetric relations. The vault writes both ends (it is a validation
#: rule there), but reading defensively costs nothing and keeps a
#: half-written pair from looking directional.
SYMMETRIC: frozenset[str] = frozenset(
    {
        "contrasts-with",
        "often-confused-with",
        "analogous-to",
        "trades-off-against",
        "equivalent-to",
        "also-known-as",
    }
)

#: Relations whose value may legitimately be a plain string instead of a
#: wikilink -- the problem a concept solves rarely deserves its own note.
#: Those are annotations, not edges: real for a question generator,
#: invisible to any graph computation.
ANNOTATABLE: frozenset[str] = frozenset({"solves", "causes", "implements", "measured-by"})

RELATIONS: frozenset[str] = frozenset(
    {
        "kind-of",
        "part-of",
        "instance-of",
        "also-known-as",
        "requires",
        "generalizes",
        "derived-from",
        "equivalent-to",
        "causes",
        "enables",
        "prevents",
        "solves",
        "implements",
        "measured-by",
        "supports",
        "refutes",
        "assumes",
        "contrasts-with",
        "analogous-to",
        "trades-off-against",
        "often-confused-with",
        "supersedes",
        "precedes",
        "next",
        "prev",
    }
)

#: Frontmatter keys that are note metadata, not relations. Anything else
#: unrecognised is reported by `vocabulary_violations()` rather than
#: silently dropped -- a typo'd relation name is a real authoring error.
NON_RELATION_KEYS: frozenset[str] = frozenset(
    {"domain", "type", "status", "tags", "aliases", "cssclasses", "reviewed", "technicity"}
)


@dataclass(frozen=True)
class Vocabulary:
    """decisions.md #69: the closed vocabulary the reader checks notes
    against. The defaults are the mirror above; `vault_rules` builds one
    from the vault's own `.claude/vault.toml`, which is the authority."""

    node_types: frozenset[str] = NODE_TYPES
    relations: frozenset[str] = RELATIONS
    annotatable: frozenset[str] = ANNOTATABLE
    symmetric: frozenset[str] = SYMMETRIC
    non_relation_keys: frozenset[str] = NON_RELATION_KEYS

_MAX_DEPTH = 64


def _wikilink_target(value: Any) -> str | None:
    """Return the note title inside a `"[[Target]]"` value, or None when
    the value is a plain string annotation rather than an edge."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.startswith("[[") and text.endswith("]]"):
        target = text[2:-2].split("|")[0].split("#")[0].strip()
        return target or None
    return None


def _iter_values(value: Any) -> Iterable[Any]:
    if isinstance(value, list):
        yield from value
    else:
        yield value


@dataclass(frozen=True)
class Ranked:
    """One row of a ranking, carrying the score's provenance so a caller
    can tell a real prerequisite depth from a fallback in-degree."""

    title: str
    score: int
    basis: str  # "requires-depth" | "discounted-backlinks"


@dataclass(frozen=True)
class Coverage:
    """What population a ranking was actually computed over. Returned
    alongside every ranking because ~90% of the vault is still untyped and
    a bare list would read as if it covered everything."""

    typed_notes: int
    total_notes: int
    typed_edges: int
    annotations: int

    @property
    def fraction(self) -> float:
        return self.typed_notes / self.total_notes if self.total_notes else 0.0

    def describe(self) -> str:
        return (
            f"{self.typed_notes} of {self.total_notes} notes typed "
            f"({self.fraction:.0%}), {self.typed_edges} edges, "
            f"{self.annotations} annotations"
        )


@dataclass
class RelationGraph:
    """The typed layer over a loaded vault.

    Keys are lowercased note titles, matching `VaultIndex`'s convention so
    the two can be cross-referenced without a second normalisation rule.
    """

    node_types: dict[str, str] = field(default_factory=dict)
    #: key -> relation -> [target keys]
    edges: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    #: key -> relation -> [free-text annotations]
    annotations: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    #: Relation names used in the vault that aren't in the vocabulary.
    unknown_relations: dict[str, list[str]] = field(default_factory=dict)
    #: Relation values pointing at notes that don't exist.
    dangling: list[tuple[str, str, str]] = field(default_factory=list)
    total_notes: int = 0
    vocabulary: Vocabulary = field(default_factory=Vocabulary)

    # --- construction -----------------------------------------------------

    @classmethod
    def from_notes(cls, notes: dict[str, Note], vocabulary: Vocabulary | None = None) -> "RelationGraph":
        vocabulary = vocabulary or Vocabulary()
        graph = cls(total_notes=len(notes), vocabulary=vocabulary)
        for key, note in notes.items():
            frontmatter = note.frontmatter or {}
            node_type = frontmatter.get("type")
            if not isinstance(node_type, str) or node_type not in vocabulary.node_types:
                # Untyped, or a type outside the vocabulary. Either way this
                # note has no typed layer; it still exists for the untyped
                # fallback, which reads the ordinary wikilink graph.
                continue
            graph.node_types[key] = node_type
            for name, raw in frontmatter.items():
                if name in vocabulary.non_relation_keys:
                    continue
                if name not in vocabulary.relations:
                    graph.unknown_relations.setdefault(key, []).append(name)
                    continue
                for value in _iter_values(raw):
                    target = _wikilink_target(value)
                    if target is None:
                        if isinstance(value, str) and value.strip():
                            graph.annotations.setdefault(key, {}).setdefault(name, []).append(value.strip())
                        continue
                    target_key = target.lower()
                    if target_key not in notes:
                        graph.dangling.append((key, name, target))
                        continue
                    if target_key == key:
                        continue  # self-edge: meaningless, drop it
                    bucket = graph.edges.setdefault(key, {}).setdefault(name, [])
                    if target_key not in bucket:
                        bucket.append(target_key)
        return graph

    # --- basic accessors --------------------------------------------------

    def is_typed(self, key: str) -> bool:
        return key in self.node_types

    def node_type(self, key: str) -> str | None:
        return self.node_types.get(key)

    def targets(self, key: str, relation: str) -> list[str]:
        return list(self.edges.get(key, {}).get(relation, []))

    def inverse(self, key: str, relation: str) -> list[str]:
        """Who points at `key` with `relation` -- what the backlinks pane
        shows, computed rather than written down."""
        return sorted(
            source for source, rels in self.edges.items() if key in rels.get(relation, ())
        )

    def annotations_for(self, key: str, relation: str | None = None) -> list[str]:
        by_relation = self.annotations.get(key, {})
        if relation is not None:
            return list(by_relation.get(relation, []))
        return [text for texts in by_relation.values() for text in texts]

    def coverage(self) -> Coverage:
        return Coverage(
            typed_notes=len(self.node_types),
            total_notes=self.total_notes,
            typed_edges=sum(len(t) for rels in self.edges.values() for t in rels.values()),
            annotations=sum(len(t) for rels in self.annotations.values() for t in rels.values()),
        )

    # --- traversal --------------------------------------------------------

    def closure(self, key: str, relation: str) -> list[str]:
        """Everything reachable from `key` by following `relation`.

        Refuses to chain a non-transitive relation: for those, the direct
        targets *are* the whole answer, because the author asserted one hop
        and nothing more. Returning a chained result there would be this
        module inventing claims -- the specific failure `part-of`'s
        six-way ambiguity guarantees.
        """
        if relation not in self.vocabulary.relations:
            raise ValueError(f"unknown relation: {relation!r}")
        direct = self.targets(key, relation)
        if relation not in TRANSITIVE:
            return sorted(direct)

        seen: set[str] = set()
        frontier = list(direct)
        depth = 0
        while frontier and depth < _MAX_DEPTH:
            nxt: list[str] = []
            for node in frontier:
                if node in seen or node == key:
                    continue
                seen.add(node)
                nxt.extend(self.targets(node, relation))
            frontier = nxt
            depth += 1
        return sorted(seen)

    def has_cycle(self, relation: str) -> list[str]:
        """Return one cycle in `relation` as a path, or [] if acyclic.

        `requires` being a DAG is what makes prerequisite depth meaningful
        and a study order computable, so it is worth being able to assert
        rather than assume.
        """
        colour: dict[str, int] = defaultdict(int)  # 0 white, 1 grey, 2 black
        found: list[str] = []

        def visit(node: str, path: list[str]) -> bool:
            colour[node] = 1
            for target in self.targets(node, relation):
                if colour[target] == 1:
                    found.extend(path + [node, target])
                    return True
                if colour[target] == 0 and visit(target, path + [node]):
                    return True
            colour[node] = 2
            return False

        for node in list(self.edges):
            if colour[node] == 0 and visit(node, []):
                return found
        return []

    def study_order(self) -> list[str]:
        """Notes in an order that never introduces a concept before
        something it `requires`. Kahn's algorithm over the requires DAG;
        ties broken alphabetically so the order is stable across runs.

        Includes any note a typed note requires, even when that target is
        itself untyped -- dropping those would silently produce an order
        that violates a prerequisite the author did write. An untyped
        target has no known prerequisites of its own, so it sorts early,
        which is the honest reading: it has to come first and we know
        nothing more about it.

        Returns structure, not policy. `moc` notes appear here like any
        other node; a caller that considers an index unteachable should
        filter on `node_type` itself.
        """
        nodes = set(self.node_types)
        for key in list(self.edges):
            nodes.update(self.targets(key, "requires"))
        prerequisites = {n: list(self.targets(n, "requires")) for n in nodes}

        # An edge `n requires t` means t has to be introduced before n, so
        # the teaching order runs opposite to the edge direction. Count
        # each note's unmet prerequisites and emit whatever has none left.
        pending = {n: len(targets) for n, targets in prerequisites.items()}
        dependents = defaultdict(list)
        for node, targets in prerequisites.items():
            for target in targets:
                dependents[target].append(node)

        ready = sorted(n for n, count in pending.items() if count == 0)
        order: list[str] = []
        while ready:
            node = ready.pop(0)
            order.append(node)
            for dependent in dependents.get(node, []):
                pending[dependent] -= 1
                if pending[dependent] == 0:
                    ready.append(dependent)
            ready.sort()
        return order

    # --- rankings ---------------------------------------------------------

    def foundational(self, limit: int = 20) -> tuple[list[Ranked], Coverage]:
        """Typed notes ranked by how many other notes transitively require
        them. This is the signal #37 wanted and raw in-degree could not
        give: an index note that everything mentions scores 0 here, because
        being mentioned is not being depended on.

        Only sound because `requires` is transitive -- see `closure()`.
        """
        counts: dict[str, int] = defaultdict(int)
        for key in self.node_types:
            for prerequisite in self.closure(key, "requires"):
                counts[prerequisite] += 1
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        return (
            [Ranked(title=k, score=v, basis="requires-depth") for k, v in ranked[:limit]],
            self.coverage(),
        )

    def discounted_backlinks(self, notes: dict[str, Note], limit: int = 20) -> list[Ranked]:
        """Untyped fallback, corrected for the one thing node types make
        cheap to fix: a link from a `moc` or `hub` is a table-of-contents
        entry, not a dependency, so it doesn't count.

        This covers the whole vault rather than only its typed tenth, which
        is why it exists at all -- `foundational()` is better but blind to
        ~90% of the notes today.
        """
        counts: dict[str, int] = defaultdict(int)
        for key, note in notes.items():
            if self.node_type(key) in INDEX_TYPES:
                continue
            for target in note.outgoing_links:
                target_key = target.lower()
                if target_key in notes and target_key != key:
                    counts[target_key] += 1
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        return [Ranked(title=k, score=v, basis="discounted-backlinks") for k, v in ranked[:limit]]

    # --- authoring checks -------------------------------------------------

    def vocabulary_violations(self) -> dict[str, list[str]]:
        """Authoring errors this reader can see: relation names outside the
        vocabulary, relation values pointing at notes that don't exist, and
        symmetric relations written from one side only.

        A dangling *prose* link is fine and even encouraged in the vault; a
        dangling *relation* is a typo, because you only declare a relation
        to something you know exists.
        """
        problems: dict[str, list[str]] = defaultdict(list)
        for key, names in self.unknown_relations.items():
            for name in names:
                problems["unknown-relation"].append(f"{key}: {name}")
        for source, relation, target in self.dangling:
            problems["dangling-target"].append(f"{source}: {relation} -> {target}")
        for key, rels in self.edges.items():
            for relation, targets in rels.items():
                if relation not in self.vocabulary.symmetric:
                    continue
                for target in targets:
                    if key not in self.edges.get(target, {}).get(relation, ()):
                        problems["asymmetric"].append(f"{key} --{relation}--> {target}")
        return dict(problems)
