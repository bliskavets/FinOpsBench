import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator.py
Creates a minimal SQLite database that contains exactly the information
needed to answer the question:
    "What is the percentage change in total trade receivables?"

Schema (initial version):
-------------------------------------------------------------
trade_receivables  – stores end-of-year balances for the line item
    year   INTEGER PRIMARY KEY
    amount REAL      -- reported amount in millions USD

Only two rows are populated (2015 and 2016) because those are the two
years referenced in the question.  Values are taken directly from the
source table in the scenario description.
-------------------------------------------------------------
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS trade_receivables (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL  -- amounts are in millions USD
        );
        """
    )

    # Clear old content just in case the script is re-run
    cur.execute("DELETE FROM trade_receivables;")

    # Insert the two required records
    data = [
        (2015, 1747.0),  # total trade receivables for 2015
        (2016, 1680.0),  # total trade receivables for 2016
    ]
    cur.executemany("INSERT INTO trade_receivables (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Filename for the generated SQLite database",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists, then build the DB
    if db_path.exists():
        db_path.unlink()  # remove existing file for a clean rebuild
    build_database(db_path)


if __name__ == "__main__":
    main()
