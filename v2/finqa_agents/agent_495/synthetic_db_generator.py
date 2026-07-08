import argparse
import sqlite3
from datetime import datetime

"""
This script builds the **minimal** sqlite database that is necessary for solving
our task.  
(An augmented – and harder – version will appear in `synthetic_db_generator_augmented.py`.)

Database name (passed through --output, default: synthetic_finance.db)
---------------------------------------------------------------------
Tables created
--------------
1. dividends
   • id                INTEGER PRIMARY KEY
   • declaration_date  TEXT   – ISO-8601 string (YYYY-MM-DD)
   • payment_date      TEXT   – ISO-8601 string
   • record_date       TEXT   – ISO-8601 string (stockholders of record date)
   • per_share         REAL   – Dividend per share (USD)
   • aggregate_million REAL   – Aggregate amount announced (in millions USD)

Only one row that is strictly needed for the question is inserted:
• declaration-date: 2016-10-26
• payment-date    : 2017-01-27
• record-date     : 2017-01-12 ← the date mentioned in the question
• per-share       : 0.29 USD   ← dividend per share
• aggregate_million: 43        ← aggregate amount in millions USD

The answer (shares ≈ 148 million) is **not** stored – it needs to be derived.
"""

def build_dividends_table(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            id INTEGER PRIMARY KEY,
            declaration_date TEXT,
            payment_date TEXT,
            record_date TEXT,
            per_share REAL,
            aggregate_million REAL
        );
        """
    )

    # Row that matters for the question
    cur.execute(
        """
        INSERT INTO dividends (
            declaration_date, payment_date, record_date, per_share, aggregate_million
        ) VALUES (?, ?, ?, ?, ?);
        """,
        (
            "2016-10-26",  # declaration date
            "2017-01-27",  # payment date
            "2017-01-12",  # stockholders of record date
            0.29,           # dividend per share in USD
            43.0            # aggregate amount in millions USD
        ),
    )

    # A couple of extra rows (not essential for the answer but realistic)
    extra_rows = [
        ("2017-02-14", "2017-04-28", "2017-03-31", 0.40, 60.0),
        ("2015-10-28", "2016-01-29", "2016-01-15", 0.29, 45.0),
    ]
    cur.executemany(
        """
        INSERT INTO dividends (declaration_date, payment_date, record_date, per_share, aggregate_million)
        VALUES (?, ?, ?, ?, ?);
        """,
        extra_rows,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    build_dividends_table(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
