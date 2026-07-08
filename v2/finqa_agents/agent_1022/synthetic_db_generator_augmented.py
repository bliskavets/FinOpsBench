#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

This **augmented** generator builds a richer SQLite database that models
multiple equity-compensation plans, several years of award activity, and
miscellaneous data that are *not* needed to answer the target question
but will make the environment more realistic (and slightly deceptive).

Tables
------
1. plans
   • plan_id   INTEGER  PRIMARY KEY
   • name      TEXT     UNIQUE
   • requires_additional_approval INTEGER  -- 0 = No, 1 = Yes

2. award_events
   • event_id      INTEGER PRIMARY KEY
   • plan_id       INTEGER  REFERENCES plans(plan_id)
   • fiscal_year   INTEGER
   • award_type    TEXT     -- "share" | "unit" | "option" | etc.
   • quantity      INTEGER  -- raw quantity, NOT value

3. plan_share_availability
   • plan_id     INTEGER REFERENCES plans(plan_id)
   • as_of       TEXT    -- ISO-8601 date string
   • shares_available INTEGER
   • PRIMARY KEY (plan_id, as_of)

4. approvals  (irrelevant for the answer but adds noise)
   • approval_id   INTEGER PRIMARY KEY
   • plan_id       INTEGER REFERENCES plans(plan_id)
   • approval_date TEXT
   • shares_approved INTEGER

5. stock_price_history (completely irrelevant noise)
   • trade_date TEXT PRIMARY KEY
   • close_price REAL

Only the first three tables are required to compute the correct answer;
other tables exist to make the database less trivial.
"""

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

###############################################################################
# Helpers
###############################################################################


def _random_price(start=50.0):
    """Generate a pseudo-random walk price sequence generator."""

    price = start
    while True:
        # daily change ±3 %
        drift = random.uniform(-0.03, 0.03)
        price *= 1 + drift
        yield round(price, 2)


###############################################################################
# Schema definition
###############################################################################


SCHEMA = {
    "plans": """
        CREATE TABLE plans (
            plan_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            requires_additional_approval INTEGER NOT NULL CHECK (requires_additional_approval IN (0,1))
        );
    """,
    "award_events": """
        CREATE TABLE award_events (
            event_id INTEGER PRIMARY KEY,
            plan_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            award_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );
    """,
    "plan_share_availability": """
        CREATE TABLE plan_share_availability (
            plan_id INTEGER NOT NULL,
            as_of TEXT NOT NULL,
            shares_available INTEGER NOT NULL,
            PRIMARY KEY (plan_id, as_of),
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );
    """,
    # Two noise tables -------------------------------------------------------
    "approvals": """
        CREATE TABLE approvals (
            approval_id INTEGER PRIMARY KEY,
            plan_id INTEGER NOT NULL,
            approval_date TEXT NOT NULL,
            shares_approved INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );
    """,
    "stock_price_history": """
        CREATE TABLE stock_price_history (
            trade_date TEXT PRIMARY KEY,
            close_price REAL NOT NULL
        );
    """,
}

###############################################################################
# Data Population
###############################################################################


def populate_plans(cur):
    plans = [
        (1, "Restricted Stock Plan for Non-Management Directors", 0),
        (2, "Employee Stock Option Plan", 1),
        (3, "Executive Performance Share Program", 1),
    ]
    cur.executemany("INSERT INTO plans VALUES (?,?,?);", plans)


def populate_award_events(cur):
    # ---------------- Plan 1: the one relevant to the answer ---------------
    plan1_events = [
        # fiscal_year, award_type, quantity
        (1, 2016, "share", 10000),
        (1, 2016, "unit", 2000),
        (1, 2017, "share", 12500),
        (1, 2017, "unit", 2200),
        (1, 2018, "share", 12228),  # value used for the final answer
        (1, 2018, "unit", 2038),    # value used for the final answer
    ]

    # ---------------- Plan 2: irrelevant noisy data ------------------------
    plan2_events = [
        (2, 2016, "option", 150000),
        (2, 2017, "option", 130000),
        (2, 2018, "option", 140000),
    ]

    # ---------------- Plan 3: more noise -----------------------------------
    plan3_events = [
        (3, 2018, "share", 50000),
        (3, 2018, "unit", 10000),
    ]

    rows = []
    eid = 1
    for (plan_id, fy, typ, qty) in plan1_events + plan2_events + plan3_events:
        rows.append((eid, plan_id, fy, typ, qty))
        eid += 1

    cur.executemany("INSERT INTO award_events VALUES (?,?,?,?,?);", rows)


def populate_share_availability(cur):
    # Plan 1 – the pertinent one
    cur.execute(
        "INSERT INTO plan_share_availability VALUES (?,?,?);",
        (
            1,
            date(2018, 9, 30).isoformat(),
            159_965,  # shares still available for directors' plan as of 2018-09-30
        ),
    )

    # A couple of misleading snapshots for other plans
    cur.executemany(
        "INSERT INTO plan_share_availability VALUES (?,?,?);",
        [
            (2, date(2018, 9, 30).isoformat(), 2_500_000),
            (3, date(2018, 9, 30).isoformat(), 750_000),
        ],
    )


def populate_approvals(cur):
    # These approvals are red-herrings (not needed for the answer)
    approvals = [
        (1, 2, "2019-01-15", 3_000_000),
        (2, 3, "2019-06-01", 1_000_000),
    ]
    cur.executemany("INSERT INTO approvals VALUES (?,?,?,?);", approvals)


def populate_stock_price_history(cur, start_date=date(2016, 1, 1), days=365 * 3):
    """Generate a fake 3-year daily price history for distraction."""

    generator = _random_price(55.0)
    rows = []
    d = start_date
    for _ in range(days):
        rows.append((d.isoformat(), next(generator)))
        d += timedelta(days=1)
    cur.executemany("INSERT INTO stock_price_history VALUES (?,?);", rows)


###############################################################################
# Main entry point
###############################################################################


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    for ddl in SCHEMA.values():
        cur.execute(ddl)

    # Populate data
    populate_plans(cur)
    populate_award_events(cur)
    populate_share_availability(cur)
    populate_approvals(cur)
    populate_stock_price_history(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
