import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
Creates a minimal SQLite database that contains the data needed to answer the
question:
    "What was the percentage change in average daily VaR in the interest rates
     risk category between 2016 and 2017?"

Database schema (initial version):
    Table: market_var
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        year                INTEGER  -- fiscal year (e.g., 2017 corresponds to the period "year ended December 2017")
        category            TEXT     -- risk category (e.g., "interest rates")
        avg_daily_var_mln   REAL     -- average daily VaR expressed in millions of USD

Only the rows strictly necessary to compute the answer are inserted, but some
additional rows for other categories are provided so that the table looks more
realistic (and to avoid giving away the answer through an overly-minimalistic
dataset).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_var (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            avg_daily_var_mln REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data derived from the scenario table
    data = [
        # Interest rates category (needed for the final computation)
        (2015, "interest rates", 47),
        (2016, "interest rates", 45),
        (2017, "interest rates", 40),
        # Other categories (not directly needed, but included for realism)
        (2015, "equity prices", 26),
        (2016, "equity prices", 25),
        (2017, "equity prices", 24),
        (2015, "currency rates", 30),
        (2016, "currency rates", 21),
        (2017, "currency rates", 12),
        (2015, "commodity prices", 20),
        (2016, "commodity prices", 17),
        (2017, "commodity prices", 13),
    ]
    cur.executemany(
        "INSERT INTO market_var (year, category, avg_daily_var_mln) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for VaR analysis scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    main(args.output)
