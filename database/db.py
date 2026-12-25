"""SQLite database initialization and helper queries."""

from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "database" / "farming_app.db"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = Path(__file__).resolve().parents[1] / DATABASE_PATH


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open a SQLite connection with dict-like row access."""
    target = Path(db_path) if db_path else DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    """Create application tables if they do not already exist."""
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schemes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    aliases_json TEXT NOT NULL,
                    benefit TEXT NOT NULL,
                    eligibility TEXT NOT NULL,
                    url TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS query_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    language TEXT NOT NULL,
                    result_summary TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )


def get_all_schemes_from_db(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Return all schemes stored in SQLite."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT id, name, aliases_json, benefit, eligibility, url FROM schemes ORDER BY id"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "name": row["name"],
            "aliases": json.loads(row["aliases_json"]),
            "benefit": row["benefit"],
            "eligibility": row["eligibility"],
            "url": row["url"],
        }
        for row in rows
    ]


def log_query_history(
    service: str,
    query_text: str,
    language: str,
    result_summary: str,
    db_path: Optional[Path] = None,
) -> None:
    """Record a farmer query/recommendation in SQLite history."""
    timestamp = datetime.now(timezone.utc).isoformat()
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO query_history (service, query_text, language, result_summary, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (service, query_text, language, result_summary[:500], timestamp),
            )


def get_recent_history(
    limit: int = 10, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    """Return most recent farmer queries."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT id, service, query_text, language, result_summary, created_at
            FROM query_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
