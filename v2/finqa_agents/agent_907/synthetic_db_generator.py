import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that contains exactly the
information required to answer the question for the *initial* environment.
The augmented version (created in a later step) will introduce extra
complexity.  For now we only model what is strictly necessary.

Schema (very small):
    contractual_obligations(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,              -- e.g. "long-term debt obligations"
        period  TEXT,               -- one of: "total", "2006", "2007", ...
        amount_millions REAL        -- numeric value without the $ sign
    )

Two rows are strictly necessary for solving the task:
    (category="long-term debt obligations", period="total", amount=4033)
    (category="long-term debt obligations", period="2007",  amount=1222)

We nevertheless add a handful of extra rows so the table doesn’t look empty
and to allow future questions/tests.
"""

def create_and_populate_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            period TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Clear any previous data (useful if script is re-run)
    cur.execute("DELETE FROM contractual_obligations;")

    # Data to insert — only what is needed + a few distractors
    data = [
        ("long-term debt obligations", "total", 4033),
        ("long-term debt obligations", "2006", 119),
        ("long-term debt obligations", "2007", 1222),
        ("long-term debt obligations", "2008", 200),
        ("long-term debt obligations", "2009", 2),
        ("long-term debt obligations", "2010", 529),
        ("long-term debt obligations", "thereafter", 1961),
        # A couple of other categories (noise)
        ("lease obligations", "total", 1150),
        ("lease obligations", "2007", 190),
        ("purchase obligations", "total", 992),
        ("purchase obligations", "2007", 28),
    ]

    cur.executemany(
        "INSERT INTO contractual_obligations (category, period, amount_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the initial environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_and_populate_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
