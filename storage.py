"""Versioned core SQLite schema for the single-node pilot.

Use a bounded SQLite busy timeout; migrate in one transaction. WAL is a local
file optimization, not a distributed database or a backup strategy.
"""
import logging
import sqlite3

SCHEMA_VERSION=3
LOG=logging.getLogger("fde.storage")
SCHEMA_V1=(
    """CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, message TEXT NOT NULL,
       prediction TEXT NOT NULL, category TEXT, status TEXT NOT NULL,
       resolution TEXT, created TEXT NOT NULL, resolved TEXT)""",
    """CREATE TABLE IF NOT EXISTS notification_outbox(case_id TEXT PRIMARY KEY,
       body TEXT NOT NULL, created TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS assignments (case_id TEXT PRIMARY KEY,
       owner TEXT NOT NULL, assigned_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS case_events (event_id INTEGER PRIMARY KEY,
       case_id TEXT NOT NULL, action TEXT NOT NULL, recorded_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS ai_suggestions (
       suggestion_id INTEGER PRIMARY KEY, case_id TEXT NOT NULL,
       category TEXT NOT NULL, source TEXT NOT NULL, configured_model TEXT NOT NULL,
       attempts INTEGER NOT NULL, latency_ms REAL NOT NULL, recorded_at TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS ai_suggestions_case ON ai_suggestions(case_id,suggestion_id)",
    """CREATE TABLE IF NOT EXISTS review_decisions (case_id TEXT PRIMARY KEY,
       rule_prediction TEXT NOT NULL,suggestion_id INTEGER,
       reviewed_category TEXT NOT NULL, recorded_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS shadow_predictions (
       case_id TEXT PRIMARY KEY, model_version TEXT NOT NULL, category TEXT,
       margin REAL, attention TEXT NOT NULL, recorded_at TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS cases_status_created ON cases(status,created)",
    "CREATE INDEX IF NOT EXISTS case_events_case ON case_events(case_id,event_id)",
    "CREATE INDEX IF NOT EXISTS shadow_predictions_recorded ON shadow_predictions(recorded_at)",
)

SCHEMA_V2=(
    """CREATE TABLE IF NOT EXISTS shadow_jobs (
       case_id TEXT PRIMARY KEY, model_version TEXT NOT NULL,
       status TEXT NOT NULL CHECK(status IN ('queued','running','succeeded','dead')),
       attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
       available_at REAL NOT NULL, lease_until REAL, lease_token TEXT,
       last_error TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS shadow_jobs_due ON shadow_jobs(status,available_at,lease_until)",
)

# Retain the original response so a client can safely retry after losing it.
SCHEMA_V3=(
    """CREATE TABLE IF NOT EXISTS intake_receipts (
       idempotency_key TEXT PRIMARY KEY, case_id TEXT NOT NULL UNIQUE,
       response_json TEXT NOT NULL, created_at TEXT NOT NULL)""",
)

def schema_version(c):
    return c.execute("PRAGMA user_version").fetchone()[0]

def locked(exc):
    code=getattr(exc,"sqlite_errorcode",None)
    return code is not None and (code&0xff) in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED)

def migrate(c):
    version=schema_version(c)
    if version>SCHEMA_VERSION:
        raise RuntimeError("Database schema is newer than this Relay release")
    if version==SCHEMA_VERSION:
        return
    # WAL needs to be requested outside a transaction. Another initializer may
    # hold the lock; migration itself will wait and check the version again.
    try:
        mode=c.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode!="wal":
            LOG.warning("WAL unavailable; retaining SQLite journal mode")
    except sqlite3.OperationalError as exc:
        if not locked(exc):
            raise
        LOG.warning("WAL initialization busy; retaining current journal mode")
    with c:
        c.execute("BEGIN IMMEDIATE")
        version=schema_version(c)
        if version>SCHEMA_VERSION:
            raise RuntimeError("Database schema is newer than this Relay release")
        if version<1:
            for statement in SCHEMA_V1:
                c.execute(statement)
            c.execute("PRAGMA user_version=1")
        if version<2:
            for statement in SCHEMA_V2:
                c.execute(statement)
            c.execute("PRAGMA user_version=2")
        if version<3:
            for statement in SCHEMA_V3:
                c.execute(statement)
            c.execute("PRAGMA user_version=3")

def connect(path):
    c=sqlite3.connect(path,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        migrate(c)
        # Preserve full synchronous durability, including WAL commits.
        c.execute("PRAGMA synchronous=FULL")
        return c
    except BaseException:
        c.close()
        raise
