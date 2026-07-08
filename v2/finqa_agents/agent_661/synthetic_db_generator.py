import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the financial scenario.
The database only contains the information necessary to answer the question:
"What was the total LIFO provisions recorded by the successor from 2007 to 2008 in millions?"

Schema (v1):
  lifo_provisions
    id              INTEGER PRIMARY KEY
    fiscal_year     INTEGER            -- the fiscal year the provision relates to
    company_type    TEXT               -- 'successor' or 'predecessor'
    amount_million  REAL               -- amount of provision (positive for provision, negative for credit)

Only a handful of rows are inserted – enough to support correct computation and add a small distraction.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lifo_provisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            company_type TEXT NOT NULL CHECK(company_type IN ('successor','predecessor')),
            amount_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    rows = [
        # Successor years relevant to the question
        (2008, "successor", 43.9),
        (2007, "successor", 6.1),
        # Some extra rows to make the data look more realistic / distracting
        (2006, "predecessor", -1.5),  # credit
        (2005, "predecessor", 2.3),
        (2009, "successor", 8.0),  # a fabricated value beyond scope
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO lifo_provisions (fiscal_year, company_type, amount_million) VALUES (?,?,?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for LIFO provision scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # Create/connect database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()