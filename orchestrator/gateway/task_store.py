"""Gateway-owned SQLite v2 task state.

The database is an application-owned API contract.  Existing databases are
never adopted or migrated in place: a release using this code must start with
an absent/empty v2 database or fail closed.
"""

import os
import re
import sqlite3
import threading

SCHEMA_VERSION = 2


def validate_task_id(task_id):
    if not isinstance(task_id, str) or not re.fullmatch(r"[0-9a-f]{32}", task_id):
        raise ValueError("invalid-task-id")
    return task_id


def _create_schema(db):
    db.execute("""CREATE TABLE tasks (
        task_id TEXT PRIMARY KEY,
        repo TEXT NOT NULL,
        issue INTEGER,
        status TEXT NOT NULL CHECK(status IN ('queued','running','completed','failed')),
        payload TEXT NOT NULL,
        result TEXT,
        job TEXT,
        role TEXT NOT NULL CHECK(role IN ('coder','doc')),
        attempts INTEGER NOT NULL DEFAULT 0,
        claim_owner TEXT,
        claimed_at REAL,
        retry_of TEXT,
        retry_key TEXT,
        config_version TEXT NOT NULL,
        config_hash TEXT NOT NULL,
        plan TEXT,
        retry_feedback TEXT,
        pr_url TEXT,
        judge_review TEXT,
        worker_endpoint_index INTEGER,
        signing_envelope TEXT,
        signing_envelope_hash TEXT,
        signing_jti TEXT,
        capability_expires_at INTEGER,
        job_ack TEXT,
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL
    )""")
    db.execute("CREATE UNIQUE INDEX task_retry_parent_v2 ON tasks(retry_of) WHERE retry_of IS NOT NULL")
    db.execute("CREATE UNIQUE INDEX task_issue_once_v2 ON tasks(repo,issue) WHERE retry_of IS NULL")
    db.execute("""CREATE TABLE task_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        created_at REAL NOT NULL,
        attempt INTEGER NOT NULL,
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        outcome TEXT NOT NULL,
        reason TEXT,
        validation_status TEXT,
        score REAL,
        review_topics TEXT NOT NULL DEFAULT '[]',
        failure_details TEXT
    )""")
    db.execute("CREATE INDEX task_events_by_task_v2 ON task_events(task_id,event_id)")
    db.execute("""CREATE TABLE agent_config_versions (
        config_hash TEXT PRIMARY KEY,
        config_version TEXT NOT NULL UNIQUE,
        revision INTEGER NOT NULL UNIQUE,
        catalog TEXT NOT NULL,
        catalog_schema TEXT NOT NULL,
        runtime_config TEXT NOT NULL,
        created_at REAL NOT NULL,
        created_by TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE agent_config_state (
        singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
        active_config_hash TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE worker_endpoint_state (
        singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
        next_index INTEGER NOT NULL
    )""")
    db.execute("INSERT INTO worker_endpoint_state(singleton,next_index) VALUES(1,0)")
    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")


def connect_task_database(path=None, init_lock=None):
    path = path or os.environ.get("TASK_DB_PATH", "/data/tasks/tasks-v2.sqlite3")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    lock = init_lock or threading.Lock()
    with lock:
        db = sqlite3.connect(path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if version == 0 and not tables:
            db.execute("BEGIN IMMEDIATE")
            try:
                _create_schema(db)
                db.commit()
            except Exception:
                db.rollback()
                db.close()
                raise
        elif version != SCHEMA_VERSION:
            db.close()
            raise RuntimeError("unsupported-task-database-version")
        return db
