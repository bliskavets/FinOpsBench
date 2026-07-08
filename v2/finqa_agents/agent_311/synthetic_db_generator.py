import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB generator (initial version)
Creates a tiny SQLite database that contains just enough information to answer the
question "what is the change in percentage points in cash-to-debt ratio from 2005 to 2006?"

The cash-to-debt ratio referred to in the report is labelled in the markdown table as
"effect of subtracting cash from debt" (which equals Cash ÷ Debt expressed as a %).
We will store this ratio in a table called `financial_ratios` with the following columns:
    id                INTEGER PRIMARY KEY
    year              INTEGER  (e.g. 2005)
    metric            TEXT     (e.g. 'cash_to_debt_ratio')
    value_percent     REAL     (percentage value, e.g. 2.9 for 2.9%)

For completeness (and to resemble the source table) we will also store a couple of
irrelevant metrics that are *not* needed to answer the question. They will make the
environment slightly more realistic but remain simple for the initial (non-augmented)
phase.
"""

def initialise_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop table if it exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS financial_ratios")

    cur.execute(
        """
        CREATE TABLE financial_ratios (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            metric        TEXT NOT NULL,
            value_percent REAL NOT NULL
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the ratios actually needed for the answer (cash-to-debt ratio a.k.a. effect of subtracting cash from debt)
    data = [
        (2005, "cash_to_debt_ratio", 1.6),
        (2006, "cash_to_debt_ratio", 2.9),
        (2007, "cash_to_debt_ratio", 3.0),  # included for realism but not required for the question
        # A couple of distracting metrics, also not required for the question
        (2005, "debt_to_capital", 53.1),
        (2006, "debt_to_capital", 52.3),
        (2007, "debt_to_capital", 57.6),
    ]

    cur.executemany(
        "INSERT INTO financial_ratios (year, metric, value_percent) VALUES (?, ?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        initialise_db(conn)
        seed_data(conn)
        print(f"Synthetic financial database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
