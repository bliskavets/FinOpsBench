import argparse
import sqlite3
from pathlib import Path

"""
This script generates a **minimal** SQLite database that contains exactly the
pieces of information required to answer the question:

    "What percentage of the letter of credit remains available as of
    December 31, 2007?"

Schema (minimal version):

1. facilities
   - id                       INTEGER PRIMARY KEY
   - facility_name            TEXT
   - total_letter_credit_cap  INTEGER    # Maximum LOC that can be issued (in millions USD)
   - currency                 TEXT       # e.g., "USD"

2. loc_outstanding
   - id                       INTEGER PRIMARY KEY
   - facility_id              INTEGER    # FK ➜ facilities.id
   - report_date              TEXT       # ISO date string YYYY-MM-DD
   - outstanding_amount       INTEGER    # In millions USD

Only one facility is strictly necessary for the basic environment, but this
structure leaves room for extensions in the augmented version.
"""

def make_connection(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY,
            facility_name TEXT NOT NULL,
            total_letter_credit_cap INTEGER NOT NULL,
            currency TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loc_outstanding (
            id INTEGER PRIMARY KEY,
            facility_id INTEGER NOT NULL,
            report_date TEXT NOT NULL,
            outstanding_amount INTEGER NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the U.S. committed bank credit facility (5-year, $600M overall, but
    # only $150M can be issued in letters of credit). The number we actually
    # need is the LOC cap = 150.
    cur.execute(
        """
        INSERT INTO facilities (facility_name, total_letter_credit_cap, currency)
        VALUES (?, ?, ?)
        """,
        ("US committed bank credit facility", 150, "USD"),
    )
    facility_id = cur.lastrowid

    # Insert outstanding amounts for 2007-12-31 (and for 2006-12-31 just to look realistic)
    cur.executemany(
        """
        INSERT INTO loc_outstanding (facility_id, report_date, outstanding_amount)
        VALUES (?, ?, ?)
        """,
        [
            (facility_id, "2006-12-31", 20),
            (facility_id, "2007-12-31", 20),
        ],
    )
    conn.commit()


def build_database(output_path: str):
    # Delete existing DB to start fresh (if any)
    if Path(output_path).exists():
        Path(output_path).unlink()

    with make_connection(output_path) as conn:
        create_tables(conn)
        seed_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for Letter-of-Credit question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")
