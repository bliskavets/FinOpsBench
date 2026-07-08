import argparse
import sqlite3
import os
from datetime import date

"""
Synthetic Database Generator for the Restricted Stock Scenario
-------------------------------------------------------------
This script builds a **minimal** SQLite database that holds just enough
information to answer the question:
    "The non-vested restricted stock balance as of December 31 2006 was what
    percent of the total shares reserved for future issuance under this plan?"

Schema (v1 – minimal):
1. plans
   - plan_id            INTEGER PRIMARY KEY
   - name               TEXT                Name/description of the plan
   - total_authorized   INTEGER             Total shares authorised (not used in v1)

2. restricted_stock_movements
   - id                 INTEGER PRIMARY KEY
   - plan_id            INTEGER            FK → plans.plan_id
   - movement_date      TEXT               ISO date string (YYYY-MM-DD)
   - movement_type      TEXT               e.g. 'non-vested', 'granted', 'vested', 'forfeited'
   - shares             INTEGER            Number of shares for the movement_type on that date
   - grant_fair_value   REAL               Weighted-average grant-date FV (when applicable)

3. plan_reservations
   - id                 INTEGER PRIMARY KEY
   - plan_id            INTEGER            FK → plans.plan_id
   - reservation_date   TEXT               ISO date string (YYYY-MM-DD)
   - shares_reserved    INTEGER            Shares reserved for future issuance on that date

Only a handful of rows are inserted – sufficient for computing:
   non_vested_2006 / reserved_2006 * 100
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# Data constants (extracted from the scenario)
PLAN_NAME = "Performance Incentive Restricted Stock Plan"
TOTAL_AUTHORISED = 800_000   # not required for the calculation, but realistic

# Movement rows we care about
NON_VESTED_2006 = 16_291

# Reservation rows
RESERVED_2006 = 659_000


def build_db(db_path: str):
    # Remove existing db if present to ensure idempotency when re-running
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id           INTEGER PRIMARY KEY,
            name              TEXT NOT NULL,
            total_authorized  INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE restricted_stock_movements (
            id               INTEGER PRIMARY KEY,
            plan_id          INTEGER NOT NULL,
            movement_date    TEXT NOT NULL,
            movement_type    TEXT NOT NULL,
            shares           INTEGER NOT NULL,
            grant_fair_value REAL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_reservations (
            id               INTEGER PRIMARY KEY,
            plan_id          INTEGER NOT NULL,
            reservation_date TEXT NOT NULL,
            shares_reserved  INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert data
    # ------------------------------------------------------------------
    # Insert plan
    cur.execute(
        "INSERT INTO plans (name, total_authorized) VALUES (?, ?);",
        (PLAN_NAME, TOTAL_AUTHORISED),
    )
    plan_id = cur.lastrowid

    # Insert restricted stock movement – we only need non-vested balance for 2006
    cur.execute(
        """
        INSERT INTO restricted_stock_movements
            (plan_id, movement_date, movement_type, shares, grant_fair_value)
        VALUES (?, ?, ?, ?, ?);
        """,
        (plan_id, "2006-12-31", "non-vested", NON_VESTED_2006, 30.80),
    )

    # Optional additional rows for realism – not strictly necessary now
    # Example: a grant row earlier in the year
    cur.execute(
        """
        INSERT INTO restricted_stock_movements
            (plan_id, movement_date, movement_type, shares, grant_fair_value)
        VALUES (?, ?, ?, ?, ?);
        """,
        (plan_id, "2006-06-01", "granted", 18698, 33.12),
    )

    # Insert reservation balance at 2006-12-31
    cur.execute(
        """
        INSERT INTO plan_reservations
            (plan_id, reservation_date, shares_reserved)
        VALUES (?, ?, ?);
        """,
        (plan_id, "2006-12-31", RESERVED_2006),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for finance QA environment")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
