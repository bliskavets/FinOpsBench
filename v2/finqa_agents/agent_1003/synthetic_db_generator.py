import argparse
import sqlite3
from datetime import datetime

"""
This script creates a minimal sqlite database with the information
that is strictly necessary to compute the answer for the question:
"As of December 31, 2014, what was the proportionate share of the company’s
unconsolidated real estate joint ventures?"

For that, we only need two numbers for the statement date 2014-12-31:
    • total aggregate debt of the unconsolidated JV’s (in billions)
    • the company’s proportionate share of that debt (in billions)

The percentage is share / total * 100 → 39.1 %.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unconsolidated_jv_debt (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_date TEXT NOT NULL,
            total_debt_billion REAL NOT NULL,
            company_share_billion REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the December 31, 2014 figures from the scenario
    cur.execute(
        """
        INSERT INTO unconsolidated_jv_debt (statement_date, total_debt_billion, company_share_billion)
        VALUES (?, ?, ?);
        """,
        ("2014-12-31", 4.6, 1.8),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic sqlite database for finance QA environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()

    # Create/connect
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database created at {args.output} (size ≈ {conn.total_changes} rows).")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
