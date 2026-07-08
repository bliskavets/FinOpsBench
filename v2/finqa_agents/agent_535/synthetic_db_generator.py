import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator.py

Creates a **minimal** SQLite database that contains the information
required to answer the question:
    "In 2018 what was the net discretionary company contribution after the
     participant forfeitures?"

Schema (one table is enough at this stage):
---------------------------------------------------------------------
    savings_plan_expenses
        year INTEGER PRIMARY KEY            -- fiscal year (e.g., 2018)
        total_expense        REAL           -- total amounts expensed for
                                              savings plans (millions)
        discretionary_contribution REAL     -- discretionary company
                                              contribution (millions)
        participant_forfeitures  REAL       -- participant forfeitures
                                              (millions)

Only three rows (2016-2018) are strictly necessary, but we also add a 2019
row to avoid an *overly trivial* dataset.
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic data mirroring the narrative figures
# ---------------------------------------------------------------------------
DATA_ROWS = [
    # year, total_expense, discretionary_contribution, participant_forfeitures
    (2016, 47.0, 6.1, 4.4),
    (2017, 47.2, 3.6, 4.6),
    (2018, 52.6, 6.7, 5.8),
    (2019, 55.0, 7.0, 5.9),  # an extra row (not needed for the answer)
]


# ---------------------------------------------------------------------------
# Generator utility
# ---------------------------------------------------------------------------

def create_database(db_path: Path) -> None:
    """Create and populate the SQLite database at *db_path*."""

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it already exists so the generator is idempotent
        cur.execute("DROP TABLE IF EXISTS savings_plan_expenses;")

        # Create schema
        cur.execute(
            """
            CREATE TABLE savings_plan_expenses (
                year INTEGER PRIMARY KEY,
                total_expense REAL NOT NULL,
                discretionary_contribution REAL NOT NULL,
                participant_forfeitures REAL NOT NULL
            );
            """
        )

        # Populate synthetic rows
        cur.executemany(
            """INSERT INTO savings_plan_expenses
                   (year, total_expense, discretionary_contribution, participant_forfeitures)
                   VALUES (?, ?, ?, ?);""",
            DATA_ROWS,
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(Path(args.output))
