import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator.py

Creates a minimal SQLite database capturing the cash-flow figures that are
necessary to answer the question:

    "In 2019 what was the net change in cash in millions?"

Schema (very small on purpose at this stage):

    CREATE TABLE cash_flows (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        year         INTEGER NOT NULL,
        category     TEXT    NOT NULL,
        amount_mm    REAL    NOT NULL   -- signed number, in millions
    );

Only three 2019 rows are required for the calculation, but we also insert the
2018 values so that the table looks realistic and can later be enriched in the
augmented version.
"""

# ---------------------------------------------------------------------------
# Source data hard-coded for determinism
# ---------------------------------------------------------------------------

DATA_2019 = {
    "net cash provided by operating activities": 2310.2,
    "net cash used for investing activities":   -4579.6,
    "net cash provided by ( used for ) financing activities": 1780.2,
}

DATA_2018 = {
    "net cash provided by operating activities": 1931.2,
    "net cash used for investing activities":    -815.1,
    "net cash provided by ( used for ) financing activities": -755.1,
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def create_schema(cursor: sqlite3.Cursor) -> None:
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_mm REAL NOT NULL
        );
        """
    )


def insert_cash_flows(cursor: sqlite3.Cursor, year: int, data: dict) -> None:
    cursor.executemany(
        "INSERT INTO cash_flows (year, category, amount_mm) VALUES (?,?,?);",
        [(year, cat, amt) for cat, amt in data.items()],
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the DB file to create")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    create_schema(cur)
    insert_cash_flows(cur, 2019, DATA_2019)
    insert_cash_flows(cur, 2018, DATA_2018)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()