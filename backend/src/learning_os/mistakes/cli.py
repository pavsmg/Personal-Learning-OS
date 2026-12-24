import argparse

from learning_os.config import get_settings
from learning_os.mistakes import archive, store


def run() -> None:
    """Forces a backup and rewrites the export now. The write-triggered path
    in store.py only fires when there is new data, which is exactly when a
    backup is least needed; this is the entry point for a real periodic
    schedule (cron, systemd timer) per decisions.md #10.
    """
    parser = argparse.ArgumentParser(description="Back up the mistake database and refresh its git-tracked export.")
    parser.add_argument("--export-only", action="store_true", help="Rewrite the JSON export without a new backup.")
    args = parser.parse_args()

    db_path = get_settings().db_path
    entries = store.query_mistakes()
    export = archive.write_export(entries, db_path)
    print(f"Exported {len(entries)} mistakes to {export}")

    # decisions.md #63: the backup entry point refreshes all three flat
    # files, not just mistakes -- previously the evidence export only
    # refreshed on evidence writes, with no manual repair path.
    evidence = store.query_evidence()
    evidence_export = archive.write_evidence_export(evidence, db_path)
    print(f"Exported {len(evidence)} evidence rows to {evidence_export}")
    reviews = store.query_reviews()
    reviews_export = archive.write_reviews_export(reviews, db_path)
    print(f"Exported {len(reviews)} reviews to {reviews_export}")
    patterns = store.query_patterns()
    occurrences = store.query_occurrences()
    checks = store.query_checks()
    patterns_export = archive.write_patterns_export(patterns, occurrences, checks, db_path)
    print(
        f"Exported {len(patterns)} patterns ({len(occurrences)} occurrences, {len(checks)} clean checks) "
        f"to {patterns_export}"
    )

    questions = store.query_questions()
    questions_export = archive.write_questions_export(questions, db_path)
    print(f"Exported {len(questions)} questions to {questions_export}")

    items, item_reviews = store.query_items(), store.query_item_reviews()
    items_export = archive.write_items_export(items, item_reviews, db_path)
    print(f"Exported {len(items)} items ({len(item_reviews)} reviews) to {items_export}")

    settings_export = archive.write_settings_export(store.query_priorities(), store.query_study_settings(), db_path)
    print(f"Exported priorities and study settings to {settings_export}")

    if args.export_only:
        return

    backup = archive.backup_database(db_path, force=True)
    if backup is None:
        print(f"No database at {db_path} — nothing to back up.")
    else:
        kept = len(sorted(archive.backups_dir(db_path).glob(f"{db_path.stem}-*.db")))
        print(f"Backed up to {backup} ({kept} of {archive.BACKUPS_TO_KEEP} kept)")
