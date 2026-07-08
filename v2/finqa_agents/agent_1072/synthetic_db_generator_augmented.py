import argparse
import os
import random
import sqlite3
from datetime import datetime


###############################################################################
# Synthetic **augmented** finance DB generator
# -------------------------------------------
# This generator deliberately builds a more complex schema than the minimal one
# required to answer the question so that tool-calling agents have to reason
# across multiple tables and filter out irrelevant data.
###############################################################################

def create_augmented_db(db_path: str):
    """Create an SQLite DB with a multi-table schema holding debt information.

    The schema is built around two core tables that together store the data
    required to compute capital lease obligations, plus several distractor
    tables/rows that are *not* needed to answer the target question.
    """

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove existing DB for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Core tables (two-hop access path)
    # ---------------------------------------------------------------------
    #   obligations_category   <1-to-many>   obligations_amounts
    # ---------------------------------------------------------------------

    cur.executescript(
        """
        DROP TABLE IF EXISTS obligations_category;
        DROP TABLE IF EXISTS obligations_amounts;

        CREATE TABLE obligations_category (
            id              INTEGER PRIMARY KEY,
            name            TEXT NOT NULL UNIQUE,
            description     TEXT
        );

        CREATE TABLE obligations_amounts (
            id              INTEGER PRIMARY KEY,
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligations_category(id)
        );
        """
    )

    # Insert categories
    categories = [
        (1, "Capital Lease Obligations", "Capital leases classified under ASC 840"),
        (2, "Operating Lease Obligations", "Long-term operating lease commitments"),
        (3, "Notes Payable", "Senior unsecured notes"),
        (4, "Credit Facility", "Senior unsecured revolving credit facility"),
    ]
    cur.executemany(
        "INSERT INTO obligations_category (id, name, description) VALUES (?, ?, ?);",
        categories,
    )

    # Insert yearly amounts – true data for *Capital Lease Obligations*
    capital_lease_amounts = [
        (1, 2011, 19681),  # $19,681 thousands
        (1, 2010, 28492),  # $28,492 thousands
    ]

    # Insert *noise* data for other categories & extra years to mislead agents
    noise_amounts = []
    random.seed(42)
    for cat_id in (2, 3, 4):
        for yr in (2009, 2010, 2011, 2012):
            # Generate a random 5-digit value
            amt = random.randint(10000, 90000)
            noise_amounts.append((cat_id, yr, amt))

    # Combine & insert
    all_amount_rows = []
    # Provide unique ids for obligations_amounts
    next_id = 1
    for cat_id, yr, amt in capital_lease_amounts + noise_amounts:
        all_amount_rows.append((next_id, cat_id, yr, amt))
        next_id += 1

    cur.executemany(
        "INSERT INTO obligations_amounts (id, category_id, year, amount_thousands) VALUES (?, ?, ?, ?);",
        all_amount_rows,
    )

    # ---------------------------------------------------------------------
    # 2. Distractor tables – never needed to answer the target question
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS debt_instruments;
        DROP TABLE IF EXISTS instrument_quotes;

        CREATE TABLE debt_instruments (
            instrument_id   INTEGER PRIMARY KEY,
            instrument_name TEXT NOT NULL,
            issue_date      TEXT,
            maturity_date   TEXT,
            coupon_rate     REAL
        );

        CREATE TABLE instrument_quotes (
            id              INTEGER PRIMARY KEY,
            instrument_id   INTEGER,
            quote_date      TEXT,
            price           REAL,
            FOREIGN KEY (instrument_id) REFERENCES debt_instruments(instrument_id)
        );
        """
    )

    # Populate distractor data (senior notes, etc.)
    instruments = [
        (1, "3.25% Senior Notes due 2015", "2010-02-01", "2015-02-01", 3.25),
        (2, "4.75% Senior Notes due 2020", "2010-02-01", "2020-02-01", 4.75),
    ]
    cur.executemany(
        "INSERT INTO debt_instruments (instrument_id, instrument_name, issue_date, maturity_date, coupon_rate) VALUES (?, ?, ?, ?, ?);",
        instruments,
    )

    # Random daily prices for a couple of dates (pure noise)
    today = datetime.utcnow().date()
    quote_rows = []
    qid = 1
    for instr_id in (1, 2):
        for delta in range(5):
            price = round(90 + random.random() * 20, 2)
            quote_rows.append((qid, instr_id, str(today), price))
            qid += 1

    cur.executemany(
        "INSERT INTO instrument_quotes (id, instrument_id, quote_date, price) VALUES (?, ?, ?, ?);",
        quote_rows,
    )

    # Finalise DB
    conn.commit()
    conn.close()


###############################################################################
# CLI
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
