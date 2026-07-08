import argparse
import sqlite3
from pathlib import Path

"""Synthetic Database Generator (basic version)

This script builds a minimal SQLite database that contains just enough
information to compute the percentage gain for the Clearwire transactions
mentioned in the scenario.

NOTE: In the evaluation harness the generator is invoked with the CLI flag
``--db_path``.  The original implementation expected ``--output`` instead,
which caused an "unrecognised arguments" error.  The script now accepts **both**
flags (they are aliases).  If both are provided, ``--db_path`` wins.
"""

###############################################################################
# Helper functions
###############################################################################

def build_db(conn: sqlite3.Connection) -> None:
    """Create and populate the *investment_transactions* table."""

    cur = conn.cursor()

    # Ensure idempotency – drop the table if it already exists.
    cur.execute("DROP TABLE IF EXISTS investment_transactions")

    # Basic schema: a single table capturing proceeds and gain per transaction
    cur.execute(
        """
        CREATE TABLE investment_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_name TEXT NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            proceeds_million REAL NOT NULL,
            gain_million     REAL NOT NULL
        )
        """
    )

    # Insert the Clearwire row (the one that is actually needed)
    cur.execute(
        """
        INSERT INTO investment_transactions
              (investment_name, fiscal_year, proceeds_million, gain_million)
        VALUES (?,?,?,?)
        """,
        ("Clearwire transactions", 2013, 470.0, 439.0),
    )

    # Insert a few irrelevant rows to avoid the database looking trivially simple
    dummy_rows = [
        ("Acquisition of ABC Corp", 2012, 150.0, 20.0),
        ("Sale of XYZ Ltd shares", 2014, 300.0, 55.0),
        ("Divestiture of FooBar Inc.", 2013, 200.0, 25.0),
    ]
    cur.executemany(
        """
        INSERT INTO investment_transactions
              (investment_name, fiscal_year, proceeds_million, gain_million)
        VALUES (?,?,?,?)
        """,
        dummy_rows,
    )

    conn.commit()

###############################################################################
# CLI entry-point
###############################################################################

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite DB.")

    # The evaluation harness may call the script with --db_path; we also allow
    # --output for backwards compatibility.
    parser.add_argument(
        "--db_path",
        help="File path where the SQLite database will be created (preferred flag)",
    )
    parser.add_argument(
        "--output",
        help="Alias for --db_path kept for compatibility with earlier versions",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Decide which path to use.  If both flags are given, prefer --db_path.
    db_path = args.db_path or args.output or "synthetic_finance.db"

    # Ensure parent directory exists.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        build_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
