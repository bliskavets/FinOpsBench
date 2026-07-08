import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script is responsible for creating a minimal SQLite database that models
only the information necessary to answer the question:
"What was the change in billions in remarketing programs between December 31,
2013 and December 31, 2012?"

Schema (v1 – non-augmented):
    remarketing_programs
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        year            INTEGER          -- 4-digit year (e.g. 2013)
        amount_billion  REAL             -- Dollar amount (in billions)

Only two records are strictly necessary, but nothing prevents us from adding
noise in later (augmented) versions.  For this basic generator we keep the
database small and focused.
"""

def create_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # ensure idempotency

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Create the single table we need for this step
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE remarketing_programs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                year            INTEGER NOT NULL,
                amount_billion  REAL    NOT NULL
            );
            """
        )

        # ------------------------------------------------------------------
        # Insert the figures extracted from the original scenario
        # ------------------------------------------------------------------
        data = [
            (2012, 7.5),  # amount supporting remarketing programs at 31-Dec-2012
            (2013, 6.6),  # amount supporting remarketing programs at 31-Dec-2013
        ]
        cur.executemany(
            "INSERT INTO remarketing_programs (year, amount_billion) VALUES (?, ?);",
            data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
