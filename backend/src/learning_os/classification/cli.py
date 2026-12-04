import argparse
import sys

from learning_os.classification.neighbor_vote import DEFAULT_MIN_VOTES, classify_by_neighbor_vote
from learning_os.classification.service import (
    DEFAULT_CONFIDENCE_THRESHOLD,
    classify_unlabeled_notes,
    maps_by_domain,
)

RETIRED_APPLY_MESSAGE = (
    "--apply was retired by decisions.md #69: the vault's knowledge tree now decides a note's "
    "domain (declared on maps, inherited by notes), so this tool no longer writes into the vault. "
    "File each note under one of the suggested maps instead."
)


def run() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Suggest a domain for vault notes that infer_domain would leave at 'general' "
            "(the vault's knowledge tree doesn't reach them yet), and the maps that carry it. "
            "Report only: nothing is written to the vault (decisions.md #69)."
        )
    )
    parser.add_argument(
        "--method",
        choices=["embeddings", "neighbor-vote"],
        default="embeddings",
        help=(
            "'embeddings': match by embedding similarity against domain centroids. "
            "'neighbor-vote': inherit a domain from a clear plurality among the note's real "
            "graph neighbors (related_notes). Default: %(default)s."
        ),
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        help="embeddings only: minimum cosine similarity to accept a classification (default: %(default)s).",
    )
    parser.add_argument(
        "--min-votes",
        type=int,
        default=DEFAULT_MIN_VOTES,
        help="neighbor-vote only: minimum agreeing neighbors required (default: %(default)s).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Retired (decisions.md #69): exits with an error. The tool only reports.",
    )
    args = parser.parse_args()
    if args.apply:
        print(RETIRED_APPLY_MESSAGE, file=sys.stderr)
        sys.exit(2)

    if args.method == "embeddings":
        results = classify_unlabeled_notes(threshold=args.threshold)
    else:
        results = classify_by_neighbor_vote(min_votes=args.min_votes)

    if not results:
        print("No notes classified.")
        return

    maps = maps_by_domain()
    for result in sorted(results, key=lambda r: -r.confidence):
        where = ", ".join(maps.get(result.domain, [])) or "no map carries this domain yet"
        print(f"{result.note_title!r} -> {result.domain} (confidence {result.confidence:.2f}) · file under: {where}")

    print(f"\n{len(results)} note(s) the tree doesn't reach yet. Nothing was written to the vault.")


if __name__ == "__main__":
    run()
