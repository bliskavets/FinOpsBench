import argparse
import sqlite3
import os
import random

"""
Augmented synthetic database generator for the Aon Corporation lease-payment
scenario.

Compared to the base version, the schema is split into multiple tables and
contains additional decoy information so that extracting the required answer
necessitates several hops across different tools.

Schema (v2 – augmented)
--------------------------------------------------------------
1. operating_lease_payments
       year INTEGER PRIMARY KEY,
       gross_payment_millions INTEGER        -- gross rental expense

2. sublease_income
       year INTEGER PRIMARY KEY,
       income_millions INTEGER               -- income that offsets gross rent

3. capital_lease_payments   (irrelevant to the final answer – distraction)
       year INTEGER,
       payment_millions INTEGER,
       PRIMARY KEY(year)
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

def reset_db(db_file: str):
    """Remove existing DB so that reruns are deterministic."""
    if os.path.exists(db_file):
        os.remove(db_file)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE operating_lease_payments (
            year INTEGER PRIMARY KEY,
            gross_payment_millions INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE sublease_income (
            year INTEGER PRIMARY KEY,
            income_millions INTEGER NOT NULL
        );
        """
    )

    # Additional decoy table
    cur.execute(
        """
        CREATE TABLE capital_lease_payments (
            year INTEGER PRIMARY KEY,
            payment_millions INTEGER NOT NULL
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the factual numbers necessary to reach the correct answer."""
    # Core data for years 2008 and 2009 (needed for the answer)
    core_operating = [
        (2008, 350),  # gross payment
        (2009, 310),
    ]
    core_sublease = [
        (2008, 33),   # sublease offset
        (2009, 35),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO operating_lease_payments (year, gross_payment_millions) VALUES (?, ?);",
        core_operating,
    )
    cur.executemany(
        "INSERT INTO sublease_income (year, income_millions) VALUES (?, ?);",
        core_sublease,
    )
    conn.commit()


def populate_decoy_data(conn: sqlite3.Connection):
    """Insert additional years and capital-lease rows to increase DB complexity."""
    # Decoy years for operating leases (not required for the answer)
    decoy_operating = [
        (2010, 270),
        (2011, 250),
        (2012, 230),
        (2013, 220),
    ]
    decoy_sublease = [
        (2010, 34),
        (2011, 36),
        (2012, 39),
        (2013, 40),
    ]

    # Capital-lease payments – completely irrelevant but plausible looking
    capital_lease_rows = [
        (year, random.randint(50, 90)) for year in range(2008, 2014)
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO operating_lease_payments (year, gross_payment_millions) VALUES (?, ?);",
        decoy_operating,
    )
    cur.executemany(
        "INSERT INTO sublease_income (year, income_millions) VALUES (?, ?);",
        decoy_sublease,
    )
    cur.executemany(
        "INSERT INTO capital_lease_payments (year, payment_millions) VALUES (?, ?);",
        capital_lease_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    reset_db(args.output)
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_decoy_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
