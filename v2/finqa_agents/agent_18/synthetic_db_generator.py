import argparse
import os
import sqlite3
from typing import Optional


###############################################################################
# Helper functions
###############################################################################

def create_connection(db_file: str) -> sqlite3.Connection:
    """Create (or recreate) an SQLite database located at *db_file*.

    If a database already exists at that path we **delete** it first so that
    each invocation produces the exact same deterministic database.
    """

    # Start from a clean slate to keep repeated runs deterministic
    if os.path.exists(db_file):
        os.remove(db_file)

    conn = sqlite3.connect(db_file)
    # In case we decide to add FKs later on…
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def generate_schema(conn: sqlite3.Connection) -> None:
    """Generate the minimal schema required for the facilities-ownership task."""

    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE facility_counts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            ownership TEXT CHECK(ownership IN ('Owned', 'Leased')) NOT NULL,
            count INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert synthetic rows that exactly mirror the numbers from the scenario."""

    rows = [
        ("United States", "Owned", 41),
        ("United States", "Leased", 1),
        ("Canada", "Owned", 2),
        ("Canada", "Leased", 0),  # explicitly 0 to keep arithmetic sane
        ("Europe", "Owned", 11),
        ("Europe", "Leased", 0),
        ("Rest of World", "Owned", 26),
        ("Rest of World", "Leased", 2),
    ]

    conn.executemany(
        "INSERT INTO facility_counts (region, ownership, count) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


###############################################################################
# CLI entry-point
###############################################################################

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    The evaluation harness historically invokes generators with the argument
    name ``--db_path``.  In our initial script we used ``--output`` instead,
    which led to an *unrecognised arguments* error.  To remain backward-
    compatible we now accept **both** names (they are aliases of each other).
    """

    parser = argparse.ArgumentParser(
        description="Generate the synthetic SQLite database for the facilities scenario",
    )

    # Support either --db_path or --output (they map to the same variable)
    parser.add_argument(
        "--db_path",
        "--output",
        dest="db_path",
        required=False,
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be written.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    conn: Optional[sqlite3.Connection] = None
    try:
        conn = create_connection(args.db_path)
        generate_schema(conn)
        populate_data(conn)
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
