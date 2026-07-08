import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator – **fixed version**.

The previous revision accepted only the CLI flag `--output`, but the
orchestration harness that evaluates agents invokes this script with the flag
`--db_path`.  Because the flag was unrecognised the script crashed, breaking
subsequent steps.

This version therefore accepts **either** flag (they are aliases that point to
the same value).  If both are supplied, `--db_path` takes precedence.

Schema (unchanged):
    Table: share_repurchase_authorizations
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        authorization_date  TEXT  – ISO-formatted date string (YYYY-MM-DD)
        amount_billion      REAL  – Authorised repurchase amount (USD billions)

Two rows are inserted corresponding to the February 2014 and February 2016
board authorisations referenced in the scenario.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchase_authorizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            authorization_date TEXT NOT NULL,
            amount_billion REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection) -> None:
    """Insert the two authorisations that matter for the question."""
    cur = conn.cursor()

    # Make the generator idempotent
    cur.execute("DELETE FROM share_repurchase_authorizations")

    authorisations = [
        ("2014-02-01", 12.0),  # February 2014: up to $12 billion
        ("2016-02-01", 10.0),  # February 2016: up to $10 billion
    ]

    cur.executemany(
        "INSERT INTO share_repurchase_authorizations (authorization_date, amount_billion) VALUES (?, ?)",
        authorisations,
    )
    conn.commit()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the share-repurchase scenario.")

    # Allow both --db_path and --output for compatibility with different runners
    parser.add_argument(
        "--db_path",
        required=False,
        help="Path where the SQLite database will be created (preferred flag)",
    )
    parser.add_argument(
        "--output",
        required=False,
        help="Alias for --db_path (kept for backwards compatibility)",
    )

    args = parser.parse_args()

    # Resolve target path: --db_path takes precedence, then --output, else default
    target_path = args.db_path or args.output or "synthetic_finance.db"

    # Ensure parent directory exists
    Path(target_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_path)
    try:
        create_tables(conn)
        populate_initial_data(conn)
        print(f"Synthetic database created at {target_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()