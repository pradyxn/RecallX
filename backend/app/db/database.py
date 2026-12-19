"""SQLite connection helpers and idempotent database initialization."""

import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = Path(__file__).with_name("schema.sql")

COMPANIES = [
    (
        "technova",
        "TechNova",
        "Company handling online order services and transactions.",
    ),
    (
        "cloudworks",
        "CloudWorks",
        "Company handling cloud services, APIs and infrastructure.",
    ),
]


def get_database_path() -> Path:
    """Return the configured SQLite database path."""
    configured_path = Path(os.getenv("DATABASE_PATH", "./data/recallx.db")).expanduser()
    path = configured_path if configured_path.is_absolute() else PROJECT_ROOT / configured_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Open a transactional connection with foreign keys and bounded lock waits."""
    connection = sqlite3.connect(
        get_database_path(),
        timeout=10.0,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    """Create tables, enable WAL, and register approved company records."""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Database schema not found: {SCHEMA_PATH}")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as connection:
        # Set WAL once during startup. Connections inherit the database journal mode.
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
        connection.executescript(schema_sql)
        connection.executemany(
            """
            INSERT INTO companies (id, name, description)
            VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                description = excluded.description
            """,
            COMPANIES,
        )


if __name__ == "__main__":
    initialize_database()
    with get_connection() as connection:
        companies = connection.execute(
            "SELECT id, name, description FROM companies ORDER BY id"
        ).fetchall()
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
        ).fetchall()
        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]

    print("\nRecallX database initialized successfully!")
    print(f"Database location: {get_database_path()}")
    print(f"Journal mode: {journal_mode}")
    print("\nRegistered companies:")
    for company in companies:
        print(f"- {company['id']}: {company['name']}")
    print("\nDatabase tables:")
    for table in tables:
        print(f"- {table['name']}")
