import argparse
import os
import sqlite3

"""
Synthetic database generator for the contractual-obligations scenario.
It materialises the different categories of obligations (long-term debt, operating leases, etc.)
with their respective payment schedules.  Only the data that are required to
answer the current question are absolutely necessary, but we add the other
rows from the disclosure so that the environment looks more realistic.
"""

OBLIGATION_ROWS = [
    # category, total, fiscal_2020, fiscal_2021_2022, fiscal_2023_2024, thereafter
    (
        "long-term debt (excl. capital leases)",
        9714.1,
        550.8,
        939.8,
        2494.3,
        5729.2,
    ),
    (
        "operating lease obligations",
        930.4,
        214.3,
        316.4,
        193.6,
        206.1,
    ),
    (
        "capital lease obligations",
        168.9,
        6.4,
        8.7,
        2.9,
        150.9,
    ),
    (
        "purchase obligations and other",
        2293.5,
        1607.0,
        292.5,
        206.7,
        187.3,
    ),
]

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            category TEXT PRIMARY KEY,
            total REAL NOT NULL,
            fiscal_2020 REAL NOT NULL,
            fiscal_2021_2022 REAL NOT NULL,
            fiscal_2023_2024 REAL NOT NULL,
            thereafter REAL NOT NULL
        );
        """
    )
    con.commit()


def populate(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO obligations
        (category, total, fiscal_2020, fiscal_2021_2022, fiscal_2023_2024, thereafter)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        OBLIGATION_ROWS,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    # Remove existing file to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
