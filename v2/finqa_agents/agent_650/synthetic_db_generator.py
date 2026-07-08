import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains exactly the facts
needed to calculate the answer to the task:
    "What percentage of the first-quarter dividend is the fourth-quarter
     dividend (for 2014)?"

Schema (non-augmented version)
------------------------------
Table: dividends_2014
    id                INTEGER  PRIMARY KEY
    quarter           INTEGER  -- 1 through 4
    dividend_amount   REAL     -- dividend per share in USD
    declaration_date  TEXT     -- stored as ISO date string YYYY-MM-DD
    record_date       TEXT
    payment_date      TEXT

Only the four 2014 quarterly dividend records are inserted.  No other data is
included at this stage so that the basic plan works but remains simple.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path to the SQLite DB file to create")
    args = parser.parse_args()

    # Remove existing DB if present to allow re-generation
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create schema
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dividends_2014 (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter          INTEGER NOT NULL,
            dividend_amount  REAL    NOT NULL,
            declaration_date TEXT    NOT NULL,
            record_date      TEXT    NOT NULL,
            payment_date     TEXT    NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert the four quarterly dividends for 2014
    # ---------------------------------------------------------------------
    rows = [
        (1, 0.0425, "2014-02-12", "2014-02-25", "2014-03-10"),
        (2, 0.0425, "2014-05-08", "2014-05-27", "2014-06-10"),
        (3, 0.0425, "2014-07-31", "2014-08-25", "2014-09-10"),
        (4, 0.0675, "2014-11-06", "2014-11-25", "2014-12-10"),
    ]

    cur.executemany(
        """
        INSERT INTO dividends_2014 (
            quarter, dividend_amount, declaration_date, record_date, payment_date
        ) VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
