import argparse
import sqlite3

"""
This script creates a **very small** SQLite database that contains only the
information required to answer the question:
    "what percent of total commitments are greater than 5 years?"

Commitments that mature **after 2019** are considered to have a tenor
"greater than 5 years" in the mocked scenario (2014 → 2020+).

Table created:
    commercial_commitments
        id                INTEGER PRIMARY KEY
        category          TEXT                -- e.g. "credit facilities"
        total_millions    REAL                -- total outstanding commitment
        exp_2015          REAL                -- commitment expiring in 2015
        exp_2016          REAL                -- commitment expiring in 2016
        exp_2017          REAL                -- commitment expiring in 2017
        exp_2018          REAL                -- commitment expiring in 2018
        exp_2019          REAL                -- commitment expiring in 2019
        exp_after_2019    REAL                -- commitment expiring after 2019 ( >5-year bucket )

All monetary figures are stored **in millions of dollars** exactly as they
appear (i.e. 1 == "$1 million"). No currency symbols are stored.

Only the numbers that matter for the computation are inserted, mirroring the
values in the disclosure.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commercial_commitments (
            id INTEGER PRIMARY KEY,
            category TEXT,
            total_millions REAL,
            exp_2015 REAL,
            exp_2016 REAL,
            exp_2017 REAL,
            exp_2018 REAL,
            exp_2019 REAL,
            exp_after_2019 REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    rows = [
        # category, total, 2015, 2016, 2017, 2018, 2019, after_2019
        ("credit facilities", 1700, 0, 0, 0, 0, 1700, 0),
        ("receivables securitization facility", 650, 0, 0, 650, 0, 0, 0),
        ("guarantees", 82, 12, 26, 10, 11, 8, 15),
        ("standby letters of credit", 40, 34, 6, 0, 0, 0, 0),
        ("total commercial commitments", 2472, 46, 32, 660, 11, 1708, 15),
    ]

    cur.executemany(
        """
        INSERT INTO commercial_commitments (
            category,
            total_millions,
            exp_2015,
            exp_2016,
            exp_2017,
            exp_2018,
            exp_2019,
            exp_after_2019
        ) VALUES (?,?,?,?,?,?,?,?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for commitments question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the SQLite database file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
