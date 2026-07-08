import argparse
import sqlite3
import os

"""
This script creates a very small synthetic SQLite database that contains just enough
information to compute Entergy New Orleans' 2003 net-income–to–net-revenue ratio.

The database purposely mirrors a very simplified financial-reporting schema:
    • table `income_statement` – one row per (company, year, metric)
        columns: id (PK), company TEXT, fiscal_year INTEGER,
                 metric TEXT, amount_millions REAL
Only the two metrics needed for the question are inserted for the 2003 fiscal year:
    – Net Income … 7.9  (in millions of USD)
    – Net Revenue … 208.3 (in millions of USD)
"""

def create_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Create table structure
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS income_statement (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                fiscal_year INTEGER NOT NULL,
                metric TEXT NOT NULL,
                amount_millions REAL NOT NULL,
                UNIQUE(company, fiscal_year, metric)
            )
            """
        )

        # Clear any existing data to make script idempotent
        cur.execute("DELETE FROM income_statement")

        # Insert the two key rows for 2003
        records = [
            ("Entergy New Orleans", 2003, "Net Income", 7.9),
            ("Entergy New Orleans", 2003, "Net Revenue", 208.3),
        ]
        cur.executemany(
            """
            INSERT OR REPLACE INTO income_statement
            (company, fiscal_year, metric, amount_millions)
            VALUES (?, ?, ?, ?)
            """,
            records,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic finance DB created at: {args.output}")


if __name__ == "__main__":
    main()
