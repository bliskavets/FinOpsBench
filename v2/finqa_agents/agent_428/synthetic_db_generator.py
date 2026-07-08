import argparse
import sqlite3
from pathlib import Path

"""
This script generates a very small SQLite database that will be enough
for an agent (via the provided tools) to answer the question:
"What percentage of Citi's home-equity portfolio as of December 31, 2015
was comprised of loans extended under home-equity lines of credit
(revolving HELOCs)?"

Schema (minimum viable):
    portfolio_snapshots
        snapshot_date        TEXT  (ISO date string)
        total_billion        REAL  (total home-equity portfolio, in billions $)
        heloc_billion        REAL  (portion that is HELOCs, in billions $)
        fixed_billion        REAL  (portion that is fixed-rate loans, in billions $)

Only a single row for 2015-12-31 is inserted with the figures taken from
the scenario description: total 22.8, HELOC 16.5, fixed 6.3.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS portfolio_snapshots (
            snapshot_date   TEXT PRIMARY KEY,
            total_billion   REAL NOT NULL,
            heloc_billion   REAL NOT NULL,
            fixed_billion   REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO portfolio_snapshots
            (snapshot_date, total_billion, heloc_billion, fixed_billion)
        VALUES
            (?, ?, ?, ?);
        """,
        ("2015-12-31", 22.8, 16.5, 6.3),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()