import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
Creates a very small SQLite database that captures just enough information
from the Fifth Third Bancorp 10-K excerpt for an agent to be able to answer
our target question:
    "What was the average securitisation rate of standby letters of credit
     as of December 2008 and 2007?"

For the minimal version of the environment we only model one concept – the
percentage of standby letters-of-credit that were secured in each year.  We
store this in a single table `letters_of_credit_security` with the following
schema:
    year                INTEGER PRIMARY KEY
    secured_percentage  INTEGER   -- e.g. 66 meaning 66 %

Two rows are inserted for the years 2008 and 2007 with the values 66 and 70
respectively.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS letters_of_credit_security (
            year                INTEGER PRIMARY KEY,
            secured_percentage  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    records = [
        (2008, 66),
        (2007, 70),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO letters_of_credit_security (year, secured_percentage) VALUES (?, ?);",
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
