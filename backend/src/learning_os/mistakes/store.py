import json
import sqlite3
from datetime import datetime

from learning_os.config import get_settings
from learning_os.mistakes import archive
from learning_os.mistakes.models import (
    Evidence,
    EvidenceReview,
    MistakeEntry,
    Pattern,
    PatternCheck,
    PatternOccurrence,
    Item,
    ItemReview,
    Question,
)

# decisions.md #63: versioned schema. Fresh databases get the full
# constraints below; databases created before this entry keep their
# existing table definitions (SQLite cannot add CHECKs via ALTER) and
# rely on the pydantic validation enforced on every write path plus the
# UNIQUE index, which *can* be added to an existing table.
#
# decisions.md #66: bumped to 2 to add the lookup indexes below. The
# version is now actually *compared* before migrating rather than merely
# stamped, so raising this number is what makes an existing database pick
# up the new indexes on its next connection.
#
# decisions.md #81: bumped to 3 for the patterns tables, which an existing
# database gains on its next connection (every statement is IF NOT EXISTS).
#
# decisions.md #90: bumped to 4 for pattern_checks, the same way.
#
# decisions.md #92: bumped to 5 for questions, and to 6 for items and
# item_reviews (step 2), and to 7 for priorities and study_settings
# (step 3), the same way.
SCHEMA_VERSION = 9

SCHEMA = """
CREATE TABLE IF NOT EXISTS mistakes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL CHECK (length(domain) > 0),
    concept TEXT NOT NULL CHECK (length(concept) > 0),
    explanation TEXT NOT NULL CHECK (length(explanation) > 0),
    category TEXT NOT NULL CHECK (length(category) > 0),
    severity TEXT NOT NULL CHECK (length(severity) > 0),
    timestamp TEXT NOT NULL CHECK (length(timestamp) > 0),
    corrected INTEGER NOT NULL CHECK (corrected IN (0, 1)),
    confidence REAL NOT NULL CHECK (confidence BETWEEN 0.0 AND 1.0),
    related_notes TEXT NOT NULL
);
"""

# decisions.md #44: additive, not a replacement for `mistakes` -- no
# foreign key between the two, joined at query time by (domain, concept).
EVIDENCE_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL CHECK (length(domain) > 0),
    concept TEXT NOT NULL CHECK (length(concept) > 0),
    timestamp TEXT NOT NULL CHECK (length(timestamp) > 0),
    outcome TEXT NOT NULL CHECK (outcome IN (
        'not_reached', 'incorrect', 'partial', 'correct',
        'correct_with_application')),
    quality REAL NOT NULL CHECK (quality BETWEEN 0.0 AND 1.0),
    source TEXT NOT NULL CHECK (length(source) > 0),
    session_id TEXT NOT NULL CHECK (length(session_id) > 0)
);
"""

# decisions.md #63: one UNIQUE key per graded concept per session, compared
# case-insensitively like every other (domain, concept) lookup in this
# module. Enforced as an index (not inline) so pre-#63 databases gain it
# via migration without a table rebuild. First write wins: a re-grade of
# the same session keeps the original rows (INSERT OR IGNORE).
EVIDENCE_UNIQUE_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_evidence_session_concept
    ON evidence (session_id, domain COLLATE NOCASE, concept COLLATE NOCASE);
"""

# decisions.md #66: lookup indexes for the paths that were full scans.
# The UNIQUE index above leads with session_id, so it cannot serve the
# most common query shape -- scoring asks for (domain, concept) with no
# session at all. COLLATE NOCASE on each column matches how every lookup
# in this module compares them; without it the planner won't use the
# index for a `= ? COLLATE NOCASE` predicate.
LOOKUP_INDEXES = (
    """
    CREATE INDEX IF NOT EXISTS idx_evidence_domain_concept
        ON evidence (domain COLLATE NOCASE, concept COLLATE NOCASE);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_mistakes_domain_concept
        ON mistakes (domain COLLATE NOCASE, concept COLLATE NOCASE);
    """,
    # `query_mistakes(domain=..., order_by_recent=True)` is the real
    # recency shape -- always filtered by domain first. An index on
    # timestamp alone would not serve it, since the filter would still
    # scan; leading with domain lets one index satisfy both the WHERE and
    # the ORDER BY, so the LIMIT stops early instead of sorting the lot.
    """
    CREATE INDEX IF NOT EXISTS idx_mistakes_domain_recent
        ON mistakes (domain COLLATE NOCASE, timestamp DESC);
    """,
    # insert_review's staleness check reads the latest review for one key;
    # timestamp/id descending in the index turns that into a lookup rather
    # than a scan plus a temp b-tree sort.
    """
    CREATE INDEX IF NOT EXISTS idx_reviews_key_latest
        ON evidence_reviews (session_id, domain COLLATE NOCASE,
                             concept COLLATE NOCASE, timestamp DESC, id DESC);
    """,
)

# decisions.md #63: compact session ledger -- plan metadata and grading
# state only, never transcripts (those stay in logs/<session_id>.log,
# outside the database). One row per session, written best-effort by
# sessions/service.py; scoring never reads it, so a missing row degrades
# to "unknown session" rather than wrong math.
SESSIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY CHECK (length(session_id) > 0),
    domain TEXT NOT NULL CHECK (length(domain) > 0),
    objective TEXT NOT NULL,
    concepts_json TEXT NOT NULL,
    started_at TEXT NOT NULL CHECK (length(started_at) > 0),
    finished_at TEXT,
    grading_status TEXT NOT NULL DEFAULT 'pending' CHECK (grading_status IN (
        'pending', 'graded', 'grading_failed')),
    grader_version TEXT NOT NULL DEFAULT ''
);
"""

# decisions.md #63: append-only human corrections of evidence outcomes.
# The evidence row itself is never edited -- the latest review per
# (session_id, domain, concept) wins for scoring, the full history stays
# for audit. Result-only: attribution (domain/concept) is not reviewable.
REVIEWS_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL CHECK (length(session_id) > 0),
    domain TEXT NOT NULL CHECK (length(domain) > 0),
    concept TEXT NOT NULL CHECK (length(concept) > 0),
    previous_outcome TEXT NOT NULL,
    new_outcome TEXT NOT NULL CHECK (new_outcome IN (
        'not_reached', 'incorrect', 'partial', 'correct',
        'correct_with_application')),
    reason TEXT NOT NULL CHECK (length(reason) > 0),
    reviewer TEXT NOT NULL CHECK (length(reviewer) > 0),
    timestamp TEXT NOT NULL CHECK (length(timestamp) > 0)
);
"""

# decisions.md #81: recurring error patterns and each time one shows up.
# Times seen / last seen are computed from occurrences, never stored. An
# occurrence may point at the `mistakes` row it is (save_mistake(pattern=)),
# which is how patterns link to mistakes without changing that table.
PATTERNS_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        area TEXT NOT NULL CHECK (length(area) > 0),
        name TEXT NOT NULL CHECK (length(name) > 0),
        kind TEXT CHECK (kind IS NULL OR kind IN ('knowledge', 'habit', 'transfer', 'fluency')),
        status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'watching', 'resolved')),
        diagnosis TEXT NOT NULL DEFAULT '',
        related_concepts TEXT NOT NULL DEFAULT '[]',
        source TEXT NOT NULL CHECK (length(source) > 0),
        created_at TEXT NOT NULL CHECK (length(created_at) > 0),
        updated_at TEXT NOT NULL CHECK (length(updated_at) > 0),
        kind_confirmed INTEGER NOT NULL DEFAULT 0 CHECK (kind_confirmed IN (0, 1))
    );
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_patterns_area_name
        ON patterns (area COLLATE NOCASE, name COLLATE NOCASE);
    """,
    """
    CREATE TABLE IF NOT EXISTS pattern_occurrences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pattern_id INTEGER NOT NULL REFERENCES patterns (id),
        timestamp TEXT NOT NULL CHECK (length(timestamp) > 0),
        example TEXT NOT NULL CHECK (length(example) > 0),
        correction TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL CHECK (length(source) > 0),
        session_id TEXT,
        mistake_id INTEGER REFERENCES mistakes (id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_pattern_occurrences_pattern
        ON pattern_occurrences (pattern_id, timestamp DESC);
    """,
    # decisions.md #90: deliberate checks that came out clean. With the
    # occurrences (the slips) they are the pattern's review history, which
    # its memory model is computed from on read.
    """
    CREATE TABLE IF NOT EXISTS pattern_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pattern_id INTEGER NOT NULL REFERENCES patterns (id),
        timestamp TEXT NOT NULL CHECK (length(timestamp) > 0),
        note TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL CHECK (length(source) > 0),
        session_id TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_pattern_checks_pattern
        ON pattern_checks (pattern_id, timestamp DESC);
    """,
)

# decisions.md #92: questions that show a topic the learner doesn't know
# yet. A short form of the question, never the conversation.
QUESTIONS_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL CHECK (length(topic) > 0),
        question TEXT NOT NULL CHECK (length(question) > 0),
        domain TEXT,
        source TEXT NOT NULL CHECK (length(source) > 0),
        session_id TEXT,
        timestamp TEXT NOT NULL CHECK (length(timestamp) > 0)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_questions_topic
        ON questions (topic COLLATE NOCASE, timestamp DESC);
    """,
)

# decisions.md #92 step 2: exact facts under a topic, and each time one
# came up. An item's memory model is computed from its reviews on read.
ITEMS_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL CHECK (length(topic) > 0),
        cue TEXT NOT NULL CHECK (length(cue) > 0),
        answer TEXT NOT NULL CHECK (length(answer) > 0),
        domain TEXT,
        source TEXT NOT NULL CHECK (length(source) > 0),
        created_at TEXT NOT NULL CHECK (length(created_at) > 0),
        direction TEXT NOT NULL DEFAULT 'production' CHECK (direction IN ('production', 'recognition')),
        context TEXT NOT NULL DEFAULT ''
    );
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_items_topic_cue
        ON items (topic COLLATE NOCASE, cue COLLATE NOCASE);
    """,
    """
    CREATE TABLE IF NOT EXISTS item_reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL REFERENCES items (id),
        timestamp TEXT NOT NULL CHECK (length(timestamp) > 0),
        outcome TEXT NOT NULL CHECK (outcome IN ('asked', 'missed', 'hard', 'recalled')),
        note TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL CHECK (length(source) > 0),
        session_id TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_item_reviews_item
        ON item_reviews (item_id, timestamp DESC);
    """,
)

# decisions.md #92 step 3: the learner's tier per field (a vault domain or
# map) and their study settings (per-session limits). Small key-value
# tables, the learner's choices, set through tools.
SETTINGS_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS priorities (
        field TEXT NOT NULL PRIMARY KEY COLLATE NOCASE CHECK (length(field) > 0),
        tier TEXT NOT NULL CHECK (tier IN ('priority', 'normal', 'ignore')),
        updated_at TEXT NOT NULL CHECK (length(updated_at) > 0)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS study_settings (
        key TEXT NOT NULL PRIMARY KEY CHECK (length(key) > 0),
        value INTEGER NOT NULL,
        updated_at TEXT NOT NULL CHECK (length(updated_at) > 0)
    );
    """,
)

REVIEWED_QUALITY = 1.0  # a human correction carries full certainty by construction


def _migrate(conn: sqlite3.Connection) -> None:
    """Idempotent, additive-only migration to SCHEMA_VERSION. Every
    statement is IF NOT EXISTS, so re-running on an already-migrated
    database is a no-op (verified by test).

    decisions.md #66: only called when the database's user_version differs
    from SCHEMA_VERSION. It used to run on every connection, which made
    each read execute five DDL statements and one `PRAGMA user_version`
    write -- so every read needed write access, partly defeating the WAL
    mode added right above it for concurrent readers.

    journal_mode is set here rather than per-connection because it is a
    persistent property of the database file, and setting it is itself a
    write.
    """
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(SCHEMA)
    conn.execute(EVIDENCE_SCHEMA)
    conn.execute(EVIDENCE_UNIQUE_INDEX)
    conn.execute(SESSIONS_SCHEMA)
    conn.execute(REVIEWS_SCHEMA)
    for statement in LOOKUP_INDEXES:
        conn.execute(statement)
    for statement in PATTERNS_SCHEMA:
        conn.execute(statement)
    for statement in QUESTIONS_SCHEMA:
        conn.execute(statement)
    for statement in ITEMS_SCHEMA:
        conn.execute(statement)
    # decisions.md #93 (v8): items gain direction and context. Every item
    # before v8 came from recall of the exact form, so production.
    _add_column(
        conn,
        "items",
        "direction",
        "TEXT NOT NULL DEFAULT 'production' CHECK (direction IN ('production', 'recognition'))",
    )
    _add_column(conn, "items", "context", "TEXT NOT NULL DEFAULT ''")
    # decisions.md #95 (v9): whether the learner confirmed a pattern's kind.
    # Every kind so far was a tutor's or an import's guess: unconfirmed.
    _add_column(conn, "patterns", "kind_confirmed", "INTEGER NOT NULL DEFAULT 0 CHECK (kind_confirmed IN (0, 1))")
    for statement in SETTINGS_SCHEMA:
        conn.execute(statement)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def _add_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """ALTER TABLE ADD COLUMN has no IF NOT EXISTS: check first."""
    if column not in {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _connect() -> sqlite3.Connection:
    db_path = get_settings().db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    # decisions.md #63: WAL lets a reader (planner, MCP, backup) proceed
    # while another process writes; busy_timeout turns an instant
    # "database is locked" into a bounded wait instead. busy_timeout is
    # per-connection state and costs no disk write, so it is always set;
    # journal_mode is persistent and lives in _migrate.
    conn.execute("PRAGMA busy_timeout = 5000")
    if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        _migrate(conn)
    return conn


def _row_to_entry(row: sqlite3.Row) -> MistakeEntry:
    return MistakeEntry(
        domain=row["domain"],
        concept=row["concept"],
        explanation=row["explanation"],
        category=row["category"],
        severity=row["severity"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        corrected=bool(row["corrected"]),
        confidence=row["confidence"],
        related_notes=json.loads(row["related_notes"]),
    )


def _row_to_evidence(row: sqlite3.Row) -> Evidence:
    return Evidence(
        domain=row["domain"],
        concept=row["concept"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        outcome=row["outcome"],
        quality=row["quality"],
        source=row["source"],
        session_id=row["session_id"],
    )


def _row_to_review(row: sqlite3.Row) -> EvidenceReview:
    return EvidenceReview(
        session_id=row["session_id"],
        domain=row["domain"],
        concept=row["concept"],
        previous_outcome=row["previous_outcome"],
        new_outcome=row["new_outcome"],
        reason=row["reason"],
        reviewer=row["reviewer"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
    )


def insert_mistake(entry: MistakeEntry) -> int:
    """Returns the new row's id (decisions.md #81: a pattern occurrence can
    point at it)."""
    with _connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO mistakes
                (domain, concept, explanation, category, severity, timestamp, corrected, confidence, related_notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.domain,
                entry.concept,
                entry.explanation,
                entry.category,
                entry.severity,
                entry.timestamp.isoformat(),
                int(entry.corrected),
                entry.confidence,
                json.dumps(entry.related_notes),
            ),
        )

    # Every write path in the system funnels through here, so this is the one
    # place the export and backups can be kept honest (decisions.md #46).
    archive.after_write(query_mistakes(), get_settings().db_path)
    return int(cursor.lastrowid)


def delete_mistakes(domain: str, concepts: list[str]) -> int:
    """decisions.md #81: removes the rows the old language import wrote
    as fake concepts. Matches (domain, concept) case-insensitively; returns
    how many rows went."""
    if not concepts:
        return 0
    placeholders = ", ".join("?" for _ in concepts)
    with _connect() as conn:
        cursor = conn.execute(
            f"DELETE FROM mistakes WHERE domain = ? COLLATE NOCASE "
            f"AND lower(concept) IN ({placeholders})",
            (domain, *[c.lower() for c in concepts]),
        )
        deleted = cursor.rowcount
    if deleted:
        archive.after_write(query_mistakes(), get_settings().db_path)
    return deleted


def query_mistakes(
    *,
    concept: str | None = None,
    domain: str | None = None,
    text: str | None = None,
    limit: int | None = None,
    order_by_recent: bool = False,
) -> list[MistakeEntry]:
    clauses = []
    params: list[object] = []

    if concept is not None:
        clauses.append("concept = ? COLLATE NOCASE")
        params.append(concept)
    if domain is not None:
        clauses.append("domain = ? COLLATE NOCASE")
        params.append(domain)
    if text is not None:
        clauses.append("(concept LIKE ? OR explanation LIKE ?)")
        params.extend([f"%{text}%", f"%{text}%"])

    query = "SELECT * FROM mistakes"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    if order_by_recent:
        query += " ORDER BY timestamp DESC"
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()

    return [_row_to_entry(row) for row in rows]


def insert_evidence(entry: Evidence) -> None:
    """Single-row write path (tests, backfill helpers). The live session
    path uses save_session_evidence below so a session's rows land
    atomically; both enforce the same UNIQUE key, so a duplicate raises
    here (fail fast) while the session path ignores it (idempotent)."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO evidence
                (domain, concept, timestamp, outcome, quality, source, session_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.domain,
                entry.concept,
                entry.timestamp.isoformat(),
                entry.outcome,
                entry.quality,
                entry.source,
                entry.session_id,
            ),
        )

    archive.after_evidence_write(query_evidence(), get_settings().db_path)


def save_session_evidence(entries: list[Evidence]) -> dict[str, int]:
    """decisions.md #63: the atomic, idempotent write path for one
    session's graded evidence. All inserts plus their `corrected` flips
    commit in a single transaction -- a crash mid-session can no longer
    leave half a session graded. Re-running for the same session inserts
    nothing new (UNIQUE key, first write wins) and re-applies already-
    satisfied flips as no-ops. Returns row counts for observability."""
    if not entries:
        return {"inserted": 0, "corrected": 0}
    db_path = get_settings().db_path
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        before = conn.total_changes
        for entry in entries:
            conn.execute(
                """
                INSERT OR IGNORE INTO evidence
                    (domain, concept, timestamp, outcome, quality, source, session_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.domain,
                    entry.concept,
                    entry.timestamp.isoformat(),
                    entry.outcome,
                    entry.quality,
                    entry.source,
                    entry.session_id,
                ),
            )
        inserted = conn.total_changes - before
        corrected = 0
        for entry in entries:
            if entry.outcome in ("correct", "correct_with_application"):
                cursor = conn.execute(
                    """
                    UPDATE mistakes SET corrected = 1
                    WHERE domain = ? COLLATE NOCASE
                      AND concept = ? COLLATE NOCASE
                      AND corrected = 0
                      AND timestamp <= ?
                    """,
                    (entry.domain, entry.concept, entry.timestamp.isoformat()),
                )
                corrected += cursor.rowcount

    stats = {"inserted": inserted, "corrected": corrected}
    archive.after_evidence_write(query_evidence(), db_path)
    if corrected:
        archive.after_write(query_mistakes(), db_path)
    return stats


def query_evidence(
    *,
    concept: str | None = None,
    domain: str | None = None,
    session_id: str | None = None,
    limit: int | None = None,
    order_by_recent: bool = False,
) -> list[Evidence]:
    """Raw graded rows, exactly as the grader wrote them -- the immutable
    source of truth. Scoring and display use query_evidence_effective,
    which overlays human reviews."""
    clauses = []
    params: list[object] = []

    if concept is not None:
        clauses.append("concept = ? COLLATE NOCASE")
        params.append(concept)
    if domain is not None:
        clauses.append("domain = ? COLLATE NOCASE")
        params.append(domain)
    if session_id is not None:
        clauses.append("session_id = ?")
        params.append(session_id)

    query = "SELECT * FROM evidence"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    if order_by_recent:
        query += " ORDER BY timestamp DESC"
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()

    return [_row_to_evidence(row) for row in rows]


def query_reviews(
    *,
    session_id: str | None = None,
    domain: str | None = None,
    concept: str | None = None,
) -> list[EvidenceReview]:
    """Full review history, oldest first -- audit trail, not scoring
    input. Scoring reads only the latest review per key (see
    effective_outcomes)."""
    clauses = []
    params: list[object] = []
    if session_id is not None:
        clauses.append("session_id = ?")
        params.append(session_id)
    if domain is not None:
        clauses.append("domain = ? COLLATE NOCASE")
        params.append(domain)
    if concept is not None:
        clauses.append("concept = ? COLLATE NOCASE")
        params.append(concept)

    query = "SELECT * FROM evidence_reviews"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY timestamp ASC, id ASC"

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_review(row) for row in rows]


def effective_outcomes() -> dict[tuple[str, str, str], tuple[str, float]]:
    """Latest human review per (session_id, domain, concept), as
    (new_outcome, REVIEWED_QUALITY) -- the scoring-overlay map. Keys use
    the stored session_id verbatim, domain/concept lowercased (matching
    the UNIQUE index's NOCASE semantics)."""
    effective: dict[tuple[str, str, str], tuple[str, float]] = {}
    for review in query_reviews():
        effective[(review.session_id, review.domain.lower(), review.concept.lower())] = (
            review.new_outcome,
            REVIEWED_QUALITY,
        )
    return effective


def query_evidence_effective(
    *,
    concept: str | None = None,
    domain: str | None = None,
    session_id: str | None = None,
    limit: int | None = None,
    order_by_recent: bool = False,
) -> list[Evidence]:
    """Graded rows with the latest human review overlaid (same filters as
    query_evidence). This is what scoring, the CLI, and exports display;
    query_evidence stays raw for audit."""
    overlay = effective_outcomes()
    reviewed = []
    for entry in query_evidence(
        concept=concept,
        domain=domain,
        session_id=session_id,
        limit=limit,
        order_by_recent=order_by_recent,
    ):
        key = (entry.session_id, entry.domain.lower(), entry.concept.lower())
        if key in overlay:
            outcome, quality = overlay[key]
            reviewed.append(entry.model_copy(update={"outcome": outcome, "quality": quality}))
        else:
            reviewed.append(entry)
    return reviewed


def insert_review(review: EvidenceReview) -> None:
    """Appends one human correction. Fails fast when the referenced
    evidence row does not exist, or when `previous_outcome` no longer
    matches the currently effective outcome (stale correction based on an
    outdated listing) -- the caller must re-list and re-confirm."""
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT outcome FROM evidence
            WHERE session_id = ?
              AND domain = ? COLLATE NOCASE
              AND concept = ? COLLATE NOCASE
            """,
            (review.session_id, review.domain, review.concept),
        ).fetchone()
        if row is None:
            raise KeyError(
                f"No evidence for session={review.session_id!r} "
                f"domain={review.domain!r} concept={review.concept!r}"
            )
        latest = conn.execute(
            """
            SELECT new_outcome FROM evidence_reviews
            WHERE session_id = ?
              AND domain = ? COLLATE NOCASE
              AND concept = ? COLLATE NOCASE
            ORDER BY timestamp DESC, id DESC LIMIT 1
            """,
            (review.session_id, review.domain, review.concept),
        ).fetchone()
        current = latest["new_outcome"] if latest is not None else row["outcome"]
        if current != review.previous_outcome:
            raise ValueError(
                f"Stale correction: {review.concept!r} is currently "
                f"{current!r}, not {review.previous_outcome!r} -- re-list and confirm."
            )
        conn.execute(
            """
            INSERT INTO evidence_reviews
                (session_id, domain, concept, previous_outcome, new_outcome,
                 reason, reviewer, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                review.session_id,
                review.domain,
                review.concept,
                review.previous_outcome,
                review.new_outcome,
                review.reason,
                review.reviewer,
                review.timestamp.isoformat(),
            ),
        )

    archive.after_reviews_write(query_reviews(), get_settings().db_path)


def mark_corrected(domain: str, concept: str, before: datetime) -> int:
    """Flips corrected=True on mistakes rows for (domain, concept) recorded
    at or before `before` -- decisions.md #44 point 6. Re-runs the mistakes
    archive hook since this mutates rows already committed there."""
    with _connect() as conn:
        cursor = conn.execute(
            """
            UPDATE mistakes SET corrected = 1
            WHERE domain = ? COLLATE NOCASE
              AND concept = ? COLLATE NOCASE
              AND corrected = 0
              AND timestamp <= ?
            """,
            (domain, concept, before.isoformat()),
        )
        affected = cursor.rowcount

    if affected:
        archive.after_write(query_mistakes(), get_settings().db_path)
    return affected


def save_session(
    session_id: str,
    domain: str,
    objective: str,
    concepts: list[str],
    started_at: datetime,
    grader_version: str = "",
) -> None:
    """Best-effort ledger write for a new session plan. INSERT OR IGNORE:
    a retried create with the same id keeps the original row."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO sessions
                (session_id, domain, objective, concepts_json, started_at,
                 grading_status, grader_version)
            VALUES (?, ?, ?, ?, ?, 'pending', ?)
            """,
            (session_id, domain, objective, json.dumps(concepts), started_at.isoformat(), grader_version),
        )


def mark_session(session_id: str, finished_at: datetime, grading_status: str) -> None:
    """Records session teardown state. Unknown ids are ignored (the
    ledger is observability, never load-bearing for scoring)."""
    with _connect() as conn:
        conn.execute(
            "UPDATE sessions SET finished_at = ?, grading_status = ? WHERE session_id = ?",
            (finished_at.isoformat(), grading_status, session_id),
        )


def query_sessions(session_id: str | None = None) -> list[dict]:
    """Ledger rows for inspection/debugging. Plain dicts, not models --
    this table is observability, not the scoring contract."""
    with _connect() as conn:
        if session_id is not None:
            rows = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sessions ORDER BY started_at DESC").fetchall()
    return [dict(row) | {"concepts": json.loads(row["concepts_json"])} for row in rows]


# ---------------------------------------------------------------------------
# decisions.md #81: error patterns


def _pattern_row(conn: sqlite3.Connection, area: str, name: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM patterns WHERE area = ? COLLATE NOCASE AND name = ? COLLATE NOCASE", (area, name)
    ).fetchone()


def upsert_pattern(
    area: str,
    name: str,
    source: str,
    now: datetime,
    kind: str | None = None,
    related_concepts: list[str] | None = None,
) -> int:
    """The pattern's id, creating it if it's new. On an existing pattern a
    given kind fills an empty one (never overwrites: update_pattern does
    that) and related concepts are merged in."""
    with _connect() as conn:
        row = _pattern_row(conn, area, name)
        if row is None:
            cursor = conn.execute(
                """
                INSERT INTO patterns (area, name, kind, related_concepts, source, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (area, name, kind, json.dumps(related_concepts or []), source, now.isoformat(), now.isoformat()),
            )
            return int(cursor.lastrowid)
        merged = list(json.loads(row["related_concepts"]))
        for concept in related_concepts or []:
            if concept.lower() not in {c.lower() for c in merged}:
                merged.append(concept)
        conn.execute(
            "UPDATE patterns SET kind = COALESCE(kind, ?), related_concepts = ?, updated_at = ? WHERE id = ?",
            (kind, json.dumps(merged), now.isoformat(), row["id"]),
        )
        return int(row["id"])


def insert_occurrence(
    pattern_id: int,
    timestamp: datetime,
    example: str,
    source: str,
    correction: str = "",
    session_id: str | None = None,
    mistake_id: int | None = None,
) -> None:
    """Records one occurrence. A Watching or Resolved pattern that shows up
    again is Active again (decisions.md #81 point 4, #89)."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO pattern_occurrences
                (pattern_id, timestamp, example, correction, source, session_id, mistake_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (pattern_id, timestamp.isoformat(), example, correction, source, session_id, mistake_id),
        )
        conn.execute(
            "UPDATE patterns SET status = 'active', updated_at = ? WHERE id = ? AND status IN ('watching', 'resolved')",
            (timestamp.isoformat(), pattern_id),
        )
    _after_patterns_write()


def insert_check(
    pattern_id: int, timestamp: datetime, source: str, note: str = "", session_id: str | None = None
) -> None:
    """Records one clean check of a pattern (decisions.md #90)."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO pattern_checks (pattern_id, timestamp, note, source, session_id) VALUES (?, ?, ?, ?, ?)",
            (pattern_id, timestamp.isoformat(), note, source, session_id),
        )
    _after_patterns_write()


def pattern_id(area: str, name: str) -> int | None:
    with _connect() as conn:
        row = _pattern_row(conn, area, name)
    return None if row is None else int(row["id"])


def _after_patterns_write() -> None:
    archive.after_patterns_write(query_patterns(), query_occurrences(), query_checks(), get_settings().db_path)


def update_pattern(
    area: str,
    name: str,
    now: datetime,
    status: str | None = None,
    kind: str | None = None,
    diagnosis: str | None = None,
    related_concepts: list[str] | None = None,
    kind_confirmed: bool | None = None,
) -> bool:
    """Sets whichever of status, kind, diagnosis and kind_confirmed are given, and merges
    in related concepts. False when no such pattern exists. The stored
    status only stands until the pattern's first clean check; from then on
    its memory model decides (decisions.md #90), so only the importer sets
    it."""
    with _connect() as conn:
        row = _pattern_row(conn, area, name)
        if row is None:
            return False
        merged = list(json.loads(row["related_concepts"]))
        for concept in related_concepts or []:
            if concept.lower() not in {c.lower() for c in merged}:
                merged.append(concept)
        conn.execute(
            """
            UPDATE patterns SET related_concepts = ?, status = COALESCE(?, status), kind = COALESCE(?, kind),
                diagnosis = COALESCE(?, diagnosis), kind_confirmed = COALESCE(?, kind_confirmed), updated_at = ?
            WHERE id = ?
            """,
            (
                json.dumps(merged),
                status,
                kind,
                diagnosis,
                None if kind_confirmed is None else int(kind_confirmed),
                now.isoformat(),
                row["id"],
            ),
        )
    _after_patterns_write()
    return True


RECENT_EXAMPLES = 3


def query_patterns(area: str | None = None, status: str | None = None) -> list[Pattern]:
    clauses, params = [], []
    if area is not None:
        clauses.append("p.area = ? COLLATE NOCASE")
        params.append(area)
    if status is not None:
        clauses.append("p.status = ?")
        params.append(status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with _connect() as conn:
        rows = conn.execute(
            f"""
            SELECT p.*, COUNT(o.id) AS times_seen, MAX(o.timestamp) AS last_seen
            FROM patterns p LEFT JOIN pattern_occurrences o ON o.pattern_id = p.id
            {where}
            GROUP BY p.id
            ORDER BY last_seen IS NULL, last_seen DESC, p.area, p.name
            """,
            params,
        ).fetchall()
        examples = {
            row["id"]: [
                r["example"]
                for r in conn.execute(
                    "SELECT example FROM pattern_occurrences WHERE pattern_id = ? ORDER BY timestamp DESC, id DESC LIMIT ?",
                    (row["id"], RECENT_EXAMPLES),
                )
            ]
            for row in rows
        }
    return [
        Pattern(
            area=row["area"],
            name=row["name"],
            kind=row["kind"],
            kind_confirmed=bool(row["kind_confirmed"]),
            status=row["status"],
            diagnosis=row["diagnosis"],
            related_concepts=json.loads(row["related_concepts"]),
            source=row["source"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            times_seen=row["times_seen"],
            last_seen=datetime.fromisoformat(row["last_seen"]) if row["last_seen"] else None,
            recent_examples=examples[row["id"]],
        )
        for row in rows
    ]


def query_occurrences() -> list[PatternOccurrence]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT p.area, p.name, o.* FROM pattern_occurrences o JOIN patterns p ON p.id = o.pattern_id
            ORDER BY o.timestamp, o.id
            """
        ).fetchall()
    return [
        PatternOccurrence(
            area=row["area"],
            name=row["name"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            example=row["example"],
            correction=row["correction"],
            source=row["source"],
            session_id=row["session_id"],
            mistake_id=row["mistake_id"],
        )
        for row in rows
    ]


def query_checks() -> list[PatternCheck]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT p.area, p.name, c.* FROM pattern_checks c JOIN patterns p ON p.id = c.pattern_id
            ORDER BY c.timestamp, c.id
            """
        ).fetchall()
    return [
        PatternCheck(
            area=row["area"],
            name=row["name"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            note=row["note"],
            source=row["source"],
            session_id=row["session_id"],
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# decisions.md #92: questions


def insert_question(entry: Question) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO questions (topic, question, domain, source, session_id, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            (entry.topic, entry.question, entry.domain, entry.source, entry.session_id, entry.timestamp.isoformat()),
        )
    archive.after_questions_write(query_questions(), get_settings().db_path)


def query_questions(topic: str | None = None) -> list[Question]:
    """Oldest first; `topic` matches case-insensitively."""
    with _connect() as conn:
        if topic is None:
            rows = conn.execute("SELECT * FROM questions ORDER BY timestamp, id").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM questions WHERE topic = ? COLLATE NOCASE ORDER BY timestamp, id", (topic,)
            ).fetchall()
    return [
        Question(
            topic=row["topic"],
            question=row["question"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            domain=row["domain"],
            source=row["source"],
            session_id=row["session_id"],
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# decisions.md #92 step 2: items


def insert_item(item: Item) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO items (topic, cue, answer, domain, source, created_at, direction, context)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                item.topic,
                item.cue,
                item.answer,
                item.domain,
                item.source,
                item.created_at.isoformat(),
                item.direction,
                item.context,
            ),
        )
    _after_items_write()


def insert_item_review(review: ItemReview) -> bool:
    """False when the item (topic + cue, case-insensitive) doesn't exist."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT id FROM items WHERE topic = ? COLLATE NOCASE AND cue = ? COLLATE NOCASE",
            (review.topic, review.cue),
        ).fetchone()
        if row is None:
            return False
        conn.execute(
            "INSERT INTO item_reviews (item_id, timestamp, outcome, note, source, session_id) VALUES (?, ?, ?, ?, ?, ?)",
            (row["id"], review.timestamp.isoformat(), review.outcome, review.note, review.source, review.session_id),
        )
    _after_items_write()
    return True


def _after_items_write() -> None:
    archive.after_items_write(query_items(), query_item_reviews(), get_settings().db_path)


def query_items(topic: str | None = None) -> list[Item]:
    """Oldest first; `topic` matches case-insensitively."""
    with _connect() as conn:
        if topic is None:
            rows = conn.execute("SELECT * FROM items ORDER BY created_at, id").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM items WHERE topic = ? COLLATE NOCASE ORDER BY created_at, id", (topic,)
            ).fetchall()
    return [
        Item(
            topic=row["topic"],
            cue=row["cue"],
            answer=row["answer"],
            domain=row["domain"],
            source=row["source"],
            created_at=datetime.fromisoformat(row["created_at"]),
            direction=row["direction"],
            context=row["context"],
        )
        for row in rows
    ]


def query_item_reviews() -> list[ItemReview]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT i.topic, i.cue, r.* FROM item_reviews r JOIN items i ON i.id = r.item_id
            ORDER BY r.timestamp, r.id
            """
        ).fetchall()
    return [
        ItemReview(
            topic=row["topic"],
            cue=row["cue"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            outcome=row["outcome"],
            note=row["note"],
            source=row["source"],
            session_id=row["session_id"],
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# decisions.md #92 step 3: priorities and study settings


def set_priority(field: str, tier: str, now: datetime) -> None:
    """Sets a field's tier; "normal" removes the row (normal is the default)."""
    with _connect() as conn:
        if tier == "normal":
            conn.execute("DELETE FROM priorities WHERE field = ?", (field,))
        else:
            conn.execute(
                "INSERT INTO priorities (field, tier, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT (field) DO UPDATE SET field = excluded.field, tier = excluded.tier, "
                "updated_at = excluded.updated_at",
                (field, tier, now.isoformat()),
            )
    _after_settings_write()


def query_priorities() -> dict[str, str]:
    """field -> tier, for the fields set to something other than normal."""
    with _connect() as conn:
        return {row["field"]: row["tier"] for row in conn.execute("SELECT field, tier FROM priorities ORDER BY field")}


def set_study_setting(key: str, value: int, now: datetime) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO study_settings (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            (key, value, now.isoformat()),
        )
    _after_settings_write()


def query_study_settings() -> dict[str, int]:
    with _connect() as conn:
        return {row["key"]: row["value"] for row in conn.execute("SELECT key, value FROM study_settings")}


def _after_settings_write() -> None:
    archive.after_settings_write(query_priorities(), query_study_settings(), get_settings().db_path)
