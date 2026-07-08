import argparse
import os
import sqlite3

"""
This script creates a *minimal* synthetic sqlite database that models the core facts
needed to answer the question:
    "What was vessels under construction as a percentage of total purchase price?"

Schema (minimal version):
1. acquisitions
   - id                INTEGER PRIMARY KEY
   - name              TEXT UNIQUE
   - acquisition_date  TEXT  -- ISO date, not strictly required for the task
   - total_purchase_price REAL  -- in millions USD

2. purchase_price_allocation
   - id        INTEGER PRIMARY KEY
   - acq_id    INTEGER  -- FK -> acquisitions(id)
   - item      TEXT
   - amount    REAL     -- in millions USD

Only one acquisition (Eastern Echo Holding PLC) is inserted, containing the
relevant allocation lines appearing in the scenario.  Additional, un-used lines
could be added later in the *augmented* version of the DB.
"""

def generate_db(path: str):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            acquisition_date TEXT,
            total_purchase_price REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            id INTEGER PRIMARY KEY,
            acq_id INTEGER,
            item TEXT,
            amount REAL,
            FOREIGN KEY(acq_id) REFERENCES acquisitions(id)
        );
        """
    )

    # Insert the Eastern Echo acquisition (values in millions USD)
    cur.execute(
        """
        INSERT INTO acquisitions (name, acquisition_date, total_purchase_price)
        VALUES (?, ?, ?);
        """,
        (
            "Eastern Echo Holding PLC",
            "2007-12-10",
            838.0,  # total purchase price (in millions)
        ),
    )
    acq_id = cur.lastrowid

    # Insert allocation lines (only those required to answer the question are strictly necessary)
    allocation_rows = [
        (acq_id, "cash and short-term investments", 266.0),
        (acq_id, "other current assets", 23.0),
        (acq_id, "fixed income investments held to maturity", 54.0),
        (acq_id, "vessels under construction", 694.0),
        (acq_id, "accounts payable and accrued liabilities", -17.0),
        (acq_id, "long-term debt", -182.0),
    ]

    cur.executemany(
        """
        INSERT INTO purchase_price_allocation (acq_id, item, amount)
        VALUES (?, ?, ?);
        """,
        allocation_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for acquisition data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()