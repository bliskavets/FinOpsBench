import argparse
import sqlite3

"""
This script builds a very small SQLite database that mirrors the part of the
financial disclosure we care about: the schedule of future minimum lease
commitments.  Only the information that is needed to answer the question
("What is the mathematical range for the rent obligations from 2008-2012?")
is stored.  The augmented version produced in a later step will elaborate on
this schema and add distracting data.

Table created
-------------
lease_commitments
    period TEXT PRIMARY KEY           -- e.g. "2008", "2013 and thereafter"
    rent_obligations REAL             -- numeric value without the $ sign
    sublease_rental_income REAL       -- also numeric, optional for now
    net_rent REAL                     -- also numeric, optional for now
"""

def build_database(db_path: str):
    # Connect & create table
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS lease_commitments")
    cur.execute(
        """
        CREATE TABLE lease_commitments (
            period TEXT PRIMARY KEY,
            rent_obligations REAL,
            sublease_rental_income REAL,
            net_rent REAL
        )
        """
    )

    # Insert the rows exactly as they appear in the scenario
    rows = [
        ("2008", 323.9, -40.9, 283.0),
        ("2009", 300.9, -37.5, 263.4),
        ("2010", 267.7, -31.0, 236.7),
        ("2011", 233.7, -25.7, 208.0),
        ("2012", 197.9, -20.2, 177.7),
        ("2013 and thereafter", 871.0, -33.1, 837.9),
        ("total", 2195.1, -188.4, 2006.7),
    ]

    cur.executemany(
        "INSERT INTO lease_commitments (period, rent_obligations, sublease_rental_income, net_rent) VALUES (?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
