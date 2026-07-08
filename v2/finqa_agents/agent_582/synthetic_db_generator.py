import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB generator (basic version)
# -----------------------------------------------------------------------------
# This script builds a very small SQLite database that contains exactly the
# information needed to answer the question "what percentage of capital leases
# are due in 2016?".  We purposefully keep the schema minimal at this stage –
# complexity will be increased in the augmented version generated later.
# -----------------------------------------------------------------------------

def build_connection(db_path: Path):
    """Create a SQLite connection (and the file if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create tables required for the scenario."""
    # We store each commitment amount as a separate row so that a later tool may
    # need to aggregate or filter. Keeping the schema long-form facilitates
    # multi-hop reasoning once tools are introduced.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,         -- e.g. "capital leases"
            fiscal_year INTEGER NOT NULL,      -- four-digit year such as 2015
            amount_millions REAL NOT NULL      -- amount in millions of USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data mirroring the relevant snippet of the 2014 report."""
    # For completeness we add several commitment types, although only
    # "capital leases" is strictly necessary to answer the question.
    commitments = {
        "capital leases": {2015: 36, 2016: 35, 2017: 1, 2018: 1, 2019: 1, 9999: 0},
        "operating leases": {2015: 427, 2016: 399, 2017: 366, 2018: 311, 2019: 251, 9999: 1050},
        "long-term debt": {2015: 46, 2016: 145, 2017: 79, 2018: 56, 2019: 37, 9999: 1488},
    }

    rows = []
    for desc, yearly in commitments.items():
        for year, amt in yearly.items():
            rows.append((desc, year, amt))

    conn.executemany(
        "INSERT INTO commitment_amounts(description, fiscal_year, amount_millions) VALUES(?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    if db_path.exists():
        db_path.unlink()  # rebuild from scratch each time for reproducibility

    conn = build_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()