import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator for Financial Scenario
--------------------------------------------------
This script creates a lightweight SQLite database that contains just enough
information to allow an agent (via the tool layer) to compute how cash flow from
operating activities (CFO) is affected by the year-over-year change in
"Receivables".
 
Schema (v1 – non-augmented):
    Table: financial_data
        year            INTEGER  -- e.g. 2014, 2015
        line_item       TEXT     -- e.g. "Receivables", "Inventory", ...
        amount_million  INTEGER  -- stored as an integer number of millions

Only the two rows strictly required to answer the question are inserted, but
additional rows can easily be added later when building the augmented version.
 
Content (amounts align with the scenario’s table):
    2014  Receivables  47317
    2015  Receivables  39976

After creation, the database is saved to the path provided via --output (default
"synthetic_finance.db").
"""

def build_database(db_path: Path):
    # Remove any existing file to start from scratch
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE financial_data (
            year            INTEGER NOT NULL,
            line_item       TEXT    NOT NULL,
            amount_million  INTEGER NOT NULL,
            PRIMARY KEY (year, line_item)
        );
        """
    )

    # Insert the minimal dataset needed for the task
    data_rows = [
        (2014, "Receivables", 47317),
        (2015, "Receivables", 39976),
    ]
    cur.executemany("INSERT INTO financial_data VALUES (?, ?, ?);", data_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
