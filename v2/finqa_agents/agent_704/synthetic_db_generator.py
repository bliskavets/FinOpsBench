import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that contains the information
required to answer the question:
    "what is the total value of stock options for leo p . denault , in millions?"

Schema (minimal version):
    stock_option_grants
        officer_name     TEXT   -- full name as it appears in the narrative
        grant_year       INTEGER
        option_count     INTEGER
        exercise_price   REAL   -- price per option (USD)

Only one table is necessary at this stage.  Rows are inserted for every
executive mentioned in the narrative so that the table looks realistic, but the
question can be answered with a single SELECT statement.
"""

officers_and_grants = [
    ("j . wayne leonard",          2008, 175000, 108.20),
    ("leo p . denault",            2008,  50000, 108.20),
    ("richard j . smith",          2008,  35000, 108.20),
    ("e . renae conley",           2008,  15600, 108.20),
    ("hugh t . mcdonald",          2008,   7000, 108.20),
    ("haley fisackerly",           2008,   5000, 108.20),
    ("joseph f . domino",          2008,   7000, 108.20),
    ("roderick k . west",          2008,   8000, 108.20),
    ("theodore h . bunting jr .",  2008,  18000, 108.20),
    ("carolyn shanks",             2008,   7000, 108.20),
]

def create_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists for idempotency while developing/testing
    cur.execute("DROP TABLE IF EXISTS stock_option_grants")

    cur.execute(
        """
        CREATE TABLE stock_option_grants (
            officer_name   TEXT NOT NULL,
            grant_year     INTEGER NOT NULL,
            option_count   INTEGER NOT NULL,
            exercise_price REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO stock_option_grants (officer_name, grant_year, option_count, exercise_price) VALUES (?,?,?,?)",
        officers_and_grants,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for stock option grants.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    if output_path.exists():
        output_path.unlink()  # ensure fresh rebuild

    create_database(output_path)


if __name__ == "__main__":
    main()
