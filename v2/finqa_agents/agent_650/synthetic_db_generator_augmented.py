import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
Augmented synthetic database generator for the finance dividend scenario.
The goal of this version is to make the environment noisier and require
multi-hop reasoning while still keeping the ground-truth facts intact.

Schema (augmented)
==================
1. companies
   id          INTEGER  PK
   ticker      TEXT     UNIQUE
   name        TEXT

2. dividend_events
   id                INTEGER  PK
   company_id        INTEGER  FK → companies.id
   amount            REAL     -- dividend per share (USD)
   declaration_date  TEXT     -- ISO date YYYY-MM-DD
   record_date       TEXT
   payment_date      TEXT

3. corporate_actions  (irrelevant for the question, added for noise)
   id                INTEGER  PK
   company_id        INTEGER  FK → companies.id
   action_type       TEXT      -- e.g. "buyback", "split"
   announcement_date TEXT
   notional_amount   REAL

Only the dividend_events table is necessary to solve the task, but the
additional table and extra rows make direct querying more difficult for
an agent that does not follow the intended tool abstractions.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def random_date(year: int, month: int, day: int) -> str:
    """Return ISO string for a (year, month, day) triple."""
    return f"{year:04d}-{month:02d}-{day:02d}"


def add_random_noise_dividends(cur: sqlite3.Cursor, company_id: int, years: list[int]):
    """Insert randomly-sized quarterly dividends for *years* to add distraction."""
    for yr in years:
        for q, (decl_mo, decl_day) in enumerate([(2, 10), (5, 9), (8, 11), (11, 8)], start=1):
            amount = round(random.uniform(0.02, 0.09), 4)
            declaration_date = random_date(yr, decl_mo, decl_day)
            record_date       = (datetime.strptime(declaration_date, "%Y-%m-%d") + timedelta(days=13)).strftime("%Y-%m-%d")
            payment_date      = (datetime.strptime(declaration_date, "%Y-%m-%d") + timedelta(days=28)).strftime("%Y-%m-%d")
            cur.execute(
                """
                INSERT INTO dividend_events (company_id, amount, declaration_date, record_date, payment_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (company_id, amount, declaration_date, record_date, payment_date),
            )


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create")
    args = parser.parse_args()

    # Overwrite any existing DB so that the generator is idempotent.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker  TEXT    UNIQUE NOT NULL,
            name    TEXT
        );

        CREATE TABLE dividend_events (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id        INTEGER NOT NULL,
            amount            REAL    NOT NULL,
            declaration_date  TEXT    NOT NULL,
            record_date       TEXT    NOT NULL,
            payment_date      TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE corporate_actions (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id        INTEGER NOT NULL,
            action_type       TEXT    NOT NULL,
            announcement_date TEXT    NOT NULL,
            notional_amount   REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert companies
    # ---------------------------------------------------------------------
    cur.execute("INSERT INTO companies (ticker, name) VALUES (?, ?);", ("XYZ", "XYZ Holdings Inc."))
    xyz_id = cur.lastrowid

    cur.execute("INSERT INTO companies (ticker, name) VALUES (?, ?);", ("ABC", "Alphabet Beta Corp."))
    abc_id = cur.lastrowid

    # ---------------------------------------------------------------------
    # Insert the TRUE dividend events for XYZ – year 2014 (the critical data)
    # ---------------------------------------------------------------------
    true_dividends_2014 = [
        (xyz_id, 0.0425, "2014-02-12", "2014-02-25", "2014-03-10"),  # Q1
        (xyz_id, 0.0425, "2014-05-08", "2014-05-27", "2014-06-10"),  # Q2
        (xyz_id, 0.0425, "2014-07-31", "2014-08-25", "2014-09-10"),  # Q3
        (xyz_id, 0.0675, "2014-11-06", "2014-11-25", "2014-12-10"),  # Q4
    ]
    cur.executemany(
        """
        INSERT INTO dividend_events (company_id, amount, declaration_date, record_date, payment_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        true_dividends_2014,
    )

    # ---------------------------------------------------------------------
    # Add random noise dividends for XYZ (other years) and for ABC (all years)
    # ---------------------------------------------------------------------
    random.seed(42)
    add_random_noise_dividends(cur, company_id=xyz_id, years=[2012, 2013, 2015])
    add_random_noise_dividends(cur, company_id=abc_id, years=[2013, 2014, 2015])

    # ---------------------------------------------------------------------
    # Insert some irrelevant corporate actions to further distract agents
    # ---------------------------------------------------------------------
    corp_actions = [
        (xyz_id, "buyback", "2014-11-06", 500_000_000.0),
        (abc_id, "split", "2015-07-15", None),
    ]
    cur.executemany(
        """
        INSERT INTO corporate_actions (company_id, action_type, announcement_date, notional_amount)
        VALUES (?, ?, ?, ?);
        """,
        corp_actions,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
