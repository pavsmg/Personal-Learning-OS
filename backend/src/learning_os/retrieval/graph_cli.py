"""decisions.md #62: measure the typed-relation layer against the real vault.

This is a measurement tool, not a feature. The open question #62 leaves is
whether prerequisite depth actually ranks better than raw backlink counting
on real notes -- and that is a question about *this* vault, so it has to be
answered by looking, not by a unit test over a fixture.

    uv run learning-os-graph coverage   # how much of the vault is typed
    uv run learning-os-graph rank       # the two rankings, side by side
    uv run learning-os-graph order      # a legal study order
    uv run learning-os-graph check      # authoring errors the reader can see
    uv run learning-os-graph duplicates # notes whose titles collide
"""

import argparse
import sys

from learning_os.config import get_settings
from learning_os.retrieval.index import get_vault_index
from learning_os.retrieval.loader import find_collisions, load_vault
from learning_os.retrieval.relations import RelationGraph
from learning_os.retrieval.vault_rules import load_vault_rules


def _load() -> tuple[dict, RelationGraph]:
    vault_path = get_settings().vault_path
    notes = load_vault(vault_path)
    return notes, RelationGraph.from_notes(notes, load_vault_rules(vault_path).vocabulary)


def _cmd_coverage(args: argparse.Namespace) -> int:
    notes, graph = _load()
    coverage = graph.coverage()
    print(coverage.describe())
    by_type: dict[str, int] = {}
    for node_type in graph.node_types.values():
        by_type[node_type] = by_type.get(node_type, 0) + 1
    for node_type, count in sorted(by_type.items(), key=lambda kv: -kv[1]):
        print(f"  {node_type:<10} {count}")

    used: dict[str, int] = {}
    for rels in graph.edges.values():
        for name, targets in rels.items():
            used[name] = used.get(name, 0) + len(targets)
    print("\nrelations in use:")
    for name, count in sorted(used.items(), key=lambda kv: -kv[1]):
        print(f"  {name:<22} {count}")
    return 0


def _cmd_rank(args: argparse.Namespace) -> int:
    notes, graph = _load()
    index = get_vault_index(get_settings().vault_path)

    typed, coverage = graph.foundational(limit=args.limit)
    print(f"Coverage: {coverage.describe()}\n")

    # Restrict BOTH rankings to typed notes. Comparing raw-over-the-whole-
    # vault against requires-over-the-typed-tenth would score a note 0 for
    # never having been typed and report that as disagreement, which
    # inflates the case for the typed ranking rather than testing it.
    raw_typed = sorted(
        graph.node_types,
        key=lambda key: (-index.importance(notes[key].title), key),
    )[: args.limit]

    print(f"Among the {len(graph.node_types)} typed notes only — like for like:\n")
    print(f"{'#':<4}{'by raw backlinks':<34}{'by transitive requires':<34}")
    for i in range(max(len(raw_typed), len(typed))):
        left = raw_typed[i] if i < len(raw_typed) else ""
        left_score = index.importance(notes[left].title) if left else ""
        right = typed[i].title if i < len(typed) else ""
        right_score = typed[i].score if i < len(typed) else ""
        print(
            f"{i + 1:<4}"
            f"{(left + f' ({left_score})') if left else '':<34}"
            f"{(right + f' ({right_score})') if right else '':<34}"
        )

    overlap = len(set(raw_typed) & {t.title for t in typed})
    print(f"\noverlap in top {args.limit}: {overlap}/{args.limit}")

    print("\nover-ranked by raw counting (high traffic, nothing requires them):")
    # The full ranking, not the truncated top-N: looking a score up in the
    # displayed slice would report every note below the cut as 0.
    all_ranked, _ = graph.foundational(limit=len(graph.node_types))
    typed_scores = {t.title: t.score for t in all_ranked}
    for key in raw_typed:
        if typed_scores.get(key, 0) == 0:
            title = notes[key].title
            print(
                f"  {title:<30} {index.importance(title):>3} backlinks, "
                f"0 required-by  [{graph.node_type(key)}]"
            )

    # Separately, and not as evidence: how much of the whole-vault raw
    # ranking the typed layer cannot speak to at all yet.
    whole = index.most_important(limit=args.limit)
    untyped = [s.title for s in whole if not graph.is_typed(s.title.lower())]
    if untyped:
        print(
            f"\nNot yet typed, so absent from the right-hand column "
            f"({len(untyped)}/{args.limit} of the whole-vault raw top): "
            + ", ".join(untyped)
        )
    return 0


def _cmd_order(args: argparse.Namespace) -> int:
    notes, graph = _load()
    cycle = graph.has_cycle("requires")
    if cycle:
        print(f"requires is NOT a DAG: {' -> '.join(cycle)}", file=sys.stderr)
        return 1
    order = graph.study_order()
    extra = len(order) - len(graph.node_types)
    print(
        f"requires is a DAG; {len(order)} notes in a legal order "
        f"({len(graph.node_types)} typed"
        + (f", {extra} untyped but required by one" if extra else "")
        + ")\n"
    )
    for i, key in enumerate(order[: args.limit], start=1):
        prerequisites = graph.targets(key, "requires")
        suffix = f"   <- {', '.join(prerequisites)}" if prerequisites else ""
        print(f"{i:>4}. {key}{suffix}")
    if len(order) > args.limit:
        print(f"... {len(order) - args.limit} more")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    notes, graph = _load()
    problems = graph.vocabulary_violations()
    if not problems:
        print("No authoring problems found.")
        return 0
    for kind, items in sorted(problems.items()):
        print(f"{kind} ({len(items)}):")
        for item in items:
            print(f"  {item}")
    return 1


_TIER_BLURB = {
    "exact": "same title -- these share one key in load_vault, so one silently replaces the other",
    "punctuation": "same but for case/spacing/punctuation -- almost always one concept written twice",
    "suffix": "plural/gerund variants -- review only, real distinct concepts land here too",
}


def _cmd_duplicates(args: argparse.Namespace) -> int:
    vault = get_settings().vault_path
    collisions = find_collisions(vault)
    if not collisions:
        print("No title collisions found.")
        return 0

    for tier in ("exact", "punctuation", "suffix"):
        group = [c for c in collisions if c.tier == tier]
        if not group:
            continue
        print(f"{tier} ({len(group)}) -- {_TIER_BLURB[tier]}:")
        for collision in group:
            for path in collision.paths:
                print(f"  {path.relative_to(vault)}")
            print()

    # Only `exact` is an error: it corrupts what the loader returns. The
    # other two are candidates a human has to judge, and failing the command
    # on them would make it useless in a pre-commit hook.
    return 1 if any(c.tier == "exact" for c in collisions) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="learning-os-graph", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    coverage = sub.add_parser("coverage", help="how much of the vault carries typed relations")
    coverage.set_defaults(func=_cmd_coverage)

    rank = sub.add_parser("rank", help="compare raw backlinks against prerequisite depth")
    rank.add_argument("--limit", type=int, default=10)
    rank.set_defaults(func=_cmd_rank)

    order = sub.add_parser("order", help="a study order that respects prerequisites")
    order.add_argument("--limit", type=int, default=30)
    order.set_defaults(func=_cmd_order)

    check = sub.add_parser("check", help="authoring errors the reader can see")
    check.set_defaults(func=_cmd_check)

    duplicates = sub.add_parser("duplicates", help="notes whose titles collide")
    duplicates.set_defaults(func=_cmd_duplicates)
    return parser


def run() -> None:
    parser = build_parser()
    args = parser.parse_args()
    raise SystemExit(args.func(args))
