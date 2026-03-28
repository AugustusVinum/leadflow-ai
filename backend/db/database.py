import sqlite3
import logging
import os
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "leadflow.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_session():
    """Context manager that commits on success, rolls back on error."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist. Safe to call multiple times."""
    with db_session() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS leads (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT NOT NULL,
                email     TEXT NOT NULL UNIQUE,
                company   TEXT NOT NULL,
                role      TEXT NOT NULL,
                industry  TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS results (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id   INTEGER NOT NULL UNIQUE REFERENCES leads(id) ON DELETE CASCADE,
                score     INTEGER NOT NULL,
                category  TEXT NOT NULL CHECK(category IN ('hot','warm','cold')),
                reason    TEXT NOT NULL DEFAULT '',
                subject   TEXT NOT NULL DEFAULT '',
                body      TEXT NOT NULL DEFAULT '',
                status    TEXT NOT NULL DEFAULT 'pending'
                              CHECK(status IN ('pending','processing','processed','error')),
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_results_lead_id ON results(lead_id);
            CREATE INDEX IF NOT EXISTS idx_results_status  ON results(status);
        """)
    logger.info("Database initialized at %s", DB_PATH)
