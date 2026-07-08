import argparse
import sqlite3
from pathlib import Path

"""
This script creates a VERY SMALL synthetic finance database that contains
exactly the numbers required to compute the percentage change asked in the
question:
    "What is the percentage change in aggregate notional amount of outstanding
     foreign-currency hedges from 2011 to 2012?"

The table schema is intentionally minimal at this stage. A later, *augmented*
version will introduce additional tables and many more rows to make the
reasoning path longer and more deceptive for an agent.  For the initial step
however we only lay the ground-work that guarantees the correct information is
present and unambiguous.

Schema ──────────────────────────────────────────────────────────────────────
Table: hedge_notional_amounts
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    hedge_type       TEXT          -- e.g. "foreign_currency", "interest_rate"
    as_of_year       INTEGER       -- 2010, 2011, 2012, ...
    notional_value   REAL          -- numeric amount
    unit             TEXT          -- "billion" or "million"

Only two rows are required for the foreign-currency hedge type (2011 & 2012).
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_notional_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hedge_type TEXT NOT NULL,
            as_of_year INTEGER NOT NULL,
            notional_value REAL NOT NULL,
            unit TEXT NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the minimally required rows into the database."""

    data = [
        # hedge_type        year  value  unit
        ("foreign_currency", 2012, 1.3,  "billion"),
        ("foreign_currency", 2011, 1.7,  "billion"),

        # We also slip in one distractor row so that simple "SELECT * LIMIT 1"
        # type queries cannot trivially succeed (already planting the seed for
        # a harder augmented environment).
        ("interest_rate",   2012, 503,  "million"),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO hedge_notional_amounts(hedge_type, as_of_year, notional_value, unit)
        VALUES (?, ?, ?, ?)
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
