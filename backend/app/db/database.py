
import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


# Project root: RecallX/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Database schema file
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


# Company records used by RecallX
COMPANIES = [
    (
        "technova",
        "TechNova",
        "Company handling online order services and transactions."
    ),
    (
        "cloudworks",
        "CloudWorks",
        "Company handling cloud services, APIs and infrastructure."
    )
]


def get_database_path() -> Path:
    """Return the configured SQLite database path."""

    configured_path = os.getenv("DATABASE_PATH", "./data/recallx.db")

    path = Path(configured_path).expanduser()

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    path.parent.mkdir(parents=True, exist_ok=True)

    return path


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Open a database connection and safely manage transactions."""

    database_path = get_database_path()

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    # Enforce foreign key relationships
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database() -> None:
    """Create database tables and register the two companies."""

    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(
            f"Database schema not found: {SCHEMA_PATH}"
        )

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:

        # Create all tables and indexes
        connection.executescript(schema_sql)

        # Insert or update the two approved companies
        connection.executemany(
            """
            INSERT INTO companies (id, name, description)
            VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                description = excluded.description
            """,
            COMPANIES
        )


if __name__ == "__main__":
    initialize_database()

    with get_connection() as connection:
        companies = connection.execute(
            """
            SELECT id, name, description
            FROM companies
            ORDER BY id
            """
        ).fetchall()

        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
            """
        ).fetchall()

    print("\nRecallX database initialized successfully!")
    print(f"Database location: {get_database_path()}")

    print("\nRegistered companies:")
    for company in companies:
        print(f"- {company['id']}: {company['name']}")

    print("\nDatabase tables:")
    for table in tables:
        print(f"- {table['name']}")
