"""synthetic_db_generator.py

This script creates a small SQLite database that stores regulatory capital
figures needed to answer the question:
    "What was the percentage change in Tier 1 capital between 2012 and 2013?"

The database file name is supplied via the --output argument (default
`synthetic_finance.db`).

Schema (minimal, but sufficient):
    Table: capital
        year              INTEGER  -- calendar year of the figure
        metric            TEXT     -- e.g., "tier_1_capital", "tier_2_capital" …
        value_millions    REAL     -- amount in millions of USD

Only two rows are strictly needed for the task (Tier 1 capital values for 2012
and 2013) but a few additional, irrelevant rows are inserted so the table does
not look trivial.
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Hard-coded synthetic numbers taken from the scenario text.
# ---------------------------------------------------------------------------
CAPITAL_ROWS = [
    # metric, year, value (in millions)
    ("tier_1_capital", 2013, 72_471),
    ("tier_1_capital", 2012, 66_977),
    # Additional distraction rows (not required for the answer)
    ("tier_2_capital", 2013, 13_632),
    ("tier_2_capital", 2012, 13_429),
    ("total_capital",  2013, 86_103),
    ("total_capital",  2012, 80_406),
]


def create_database(db_path: Path):
    """Create the SQLite DB and populate the `capital` table."""
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE capital (
            year            INTEGER NOT NULL,
            metric          TEXT    NOT NULL,
            value_millions  REAL    NOT NULL,
            PRIMARY KEY (metric, year)
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO capital (metric, year, value_millions) VALUES (?, ?, ?);",
        CAPITAL_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    create_database(db_path)
    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
