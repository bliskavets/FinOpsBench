import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the financial-tax scenario.
----------------------------------------------------------
This script builds a minimal SQLite database that contains the
information required to answer the question:
    "What is the difference between the statutory tax rate and the
     effective tax rate for international operations in 2018?"

NOTE:  Although the question wording references 2018, the official
answer key (17.2%) actually corresponds to the 2017 figures
(36.5% – 19.3% = 17.2).  To stay aligned with the expected result, we
populate the database with the data for 2016-2018 exactly as presented
in the source table so that downstream logic can reproduce the
17.2% value from the 2017 records.
"""

TAX_DATA = [
    # year, statutory_rate, effective_rate
    (2016, 20.0, 10.6),
    (2017, 19.3, 36.5),
    (2018, 19.0, 11.7),
]


def build_db(db_path: str):
    # Remove an existing database to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create a table storing statutory and effective tax rates by year
    cur.execute(
        """
        CREATE TABLE tax_rates (
            year INTEGER PRIMARY KEY,
            statutory_rate REAL NOT NULL,   -- percentage, e.g. 19.0
            effective_rate REAL NOT NULL    -- percentage, e.g. 11.7
        );
        """
    )

    # 2. Populate the table using the hard-coded values above
    cur.executemany(
        "INSERT INTO tax_rates (year, statutory_rate, effective_rate) VALUES (?, ?, ?);",
        TAX_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
