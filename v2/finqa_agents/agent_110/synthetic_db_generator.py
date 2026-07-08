import argparse
import sqlite3

"""
This script creates a **minimal** synthetic finance database that contains the
information required to answer the question:
    "What was the net change in millions in unrecognized tax benefits from 2015 to 2016?"

Schema created (SQLite):
    TABLE unrecognized_tax_benefits
        year                    INTEGER PRIMARY KEY,
        balance_dec_31_million  INTEGER      -- balance of unrecognized tax benefits at year-end (in millions)
        balance_jan_1_million   INTEGER      -- optional extra information (not strictly needed for Q)
        notes                   TEXT         -- free-text column (not used for Q)

Only the data strictly required for the computation is inserted, plus a 2017
row to make the table realistic:
        Year  Balance @ 12-31 (in M)
        2015  364
        2016  352
        2017  348

Running the script:
    python synthetic_db_generator.py --output synthetic_finance.db

The generated file can later be used by higher-level abstraction tools to fetch
specific values without giving direct SQL access to the agent.
"""

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            balance_dec_31_million INTEGER NOT NULL,
            balance_jan_1_million  INTEGER,
            notes TEXT
        );
        """
    )

    # 2. Insert synthetic rows (if they don't already exist)
    data_rows = [
        (2015, 364, 384, "values adapted from disclosure"),
        (2016, 352, 364, "values adapted from disclosure"),
        (2017, 348, 352, "values adapted from disclosure"),
    ]

    for row in data_rows:
        # INSERT OR REPLACE so script can be run idempotently
        cur.execute(
            "INSERT OR REPLACE INTO unrecognized_tax_benefits (year, balance_dec_31_million, balance_jan_1_million, notes) VALUES (?,?,?,?);",
            row,
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()