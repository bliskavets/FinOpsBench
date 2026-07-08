import argparse
import sqlite3

"""
This script creates a minimal SQLite data-base that contains the information
required to answer the question:

    "What percentage of total contractual obligations … are due to purchase obligations?"

The information comes from the table in the scenario.  Only the data strictly
necessary to compute the requested percentage are stored – that is, the total
amount for every obligation type and the grand total.

Table created
-------------
commitments
    obligation_type   TEXT PRIMARY KEY
    total_amount_usd  INTEGER  -- amount expressed in whole US dollars
    less_than_1_year  INTEGER  -- included for completeness (not used)
    in_1_to_3_years   INTEGER  -- included for completeness (not used)
    in_3_to_5_years   INTEGER  -- included for completeness (not used)
    over_5_years      INTEGER  -- included for completeness (not used)

Only three rows are required: operating leases, purchase obligations, and the
grand total row.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitments (
            obligation_type   TEXT PRIMARY KEY,
            total_amount_usd  INTEGER,
            less_than_1_year  INTEGER,
            in_1_to_3_years   INTEGER,
            in_3_to_5_years   INTEGER,
            over_5_years      INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        # obligation_type, total, <1 yr, 1-3 yr, 3-5 yr, >5 yr
        ("operating leases",   43438,  6581, 11582,  9263, 16012),
        ("purchase obligations", 5078,   422,  2251,  2405,     0),
        ("total",             48516,  7003, 13833, 11668, 16012),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO commitments
        (obligation_type, total_amount_usd, less_than_1_year, in_1_to_3_years, in_3_to_5_years, over_5_years)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()