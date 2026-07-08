import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This file builds a *richer* sqlite database than the minimal one created in
step-2.  The goal is to introduce additional structure, indirections and
irrelevant data so that an autonomous agent has to perform several hops to
uncover the information that ultimately leads to the correct answer.

Schema (augmented version)
==========================

plans
-----
plan_id       INTEGER  PRIMARY KEY
canonical_name TEXT     -- e.g. "Comex Members Recognition and Retention Plan"
plan_type      TEXT     -- (pension, savings, lease, etc.)

plan_aliases
------------
alias      TEXT   PRIMARY KEY  -- e.g. "mrrp", "comex mrrp"
plan_id    INTEGER            -- FK → plans.plan_id

obligations
-----------
plan_id    INTEGER            -- FK → plans.plan_id
fiscal_year INTEGER           -- 4-digit year
amount_millions REAL          -- value in millions
PRIMARY KEY(plan_id, fiscal_year)

contributions   (IRRELEVANT for the question)
-------------
plan_id    INTEGER
fiscal_year INTEGER
contribution_millions REAL
PRIMARY KEY(plan_id, fiscal_year)

lease_commitments (IRRELEVANT noise)
-----------------
lease_id     INTEGER PRIMARY KEY
location     TEXT
term_end_year INTEGER
annual_rent_millions REAL

Only a subset of this data is required to compute the answer, but the extra
rows/columns and tables add noise to make the environment less trivial.
"""

# ---------------------------------------------------------------------------
# Constants – we keep them in one place for reproducibility
# ---------------------------------------------------------------------------

MRRP_PLAN_ID = 1  # stable identifier for the plan we actually care about


# ---------------------------------------------------------------------------
# Helper functions to create and populate tables
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE plans (
            plan_id INTEGER PRIMARY KEY,
            canonical_name TEXT NOT NULL,
            plan_type TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_aliases (
            alias TEXT PRIMARY KEY,
            plan_id INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligations (
            plan_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY(plan_id, fiscal_year),
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE contributions (
            plan_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            contribution_millions REAL NOT NULL,
            PRIMARY KEY(plan_id, fiscal_year),
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_commitments (
            lease_id INTEGER PRIMARY KEY,
            location TEXT NOT NULL,
            term_end_year INTEGER NOT NULL,
            annual_rent_millions REAL NOT NULL
        )
        """
    )

    conn.commit()


def seed_plans(conn: sqlite3.Connection):
    """Insert the canonical plan list as well as a few noisy ones."""
    plans = [
        (MRRP_PLAN_ID, "Comex Members Recognition and Retention Plan", "pension"),
        (2, "CME Supplemental Savings Plan", "savings"),
        (3, "Deferred Compensation Plan", "compensation"),
        (4, "CME Operating Lease Fund", "lease"),
        (5, "Comex Legacy Pension Plan", "pension"),
    ]
    conn.executemany("INSERT INTO plans VALUES (?,?,?)", plans)

    # Aliases – multiple, to force the agent to disambiguate
    aliases = [
        ("mrrp", MRRP_PLAN_ID),
        ("comex mrrp", MRRP_PLAN_ID),
        ("comex retention plan", MRRP_PLAN_ID),
        ("supplemental savings", 2),
        ("savings plan", 2),
        ("dcp", 3),
        ("deferred comp", 3),
        ("lease fund", 4),
        ("legacy pension", 5),
    ]
    conn.executemany("INSERT INTO plan_aliases VALUES (?,?)", aliases)

    conn.commit()


def seed_obligations(conn: sqlite3.Connection):
    random.seed(42)
    cur_year = datetime.now().year

    # Obligations for MRRP – **true values must be preserved for 2011 & 2012**
    mrrp_rows = [
        (MRRP_PLAN_ID, 2010, round(random.uniform(19.0, 20.0), 1)),
        (MRRP_PLAN_ID, 2011, 21.6),  # factual value
        (MRRP_PLAN_ID, 2012, 22.7),  # factual value
        (MRRP_PLAN_ID, 2013, round(random.uniform(22.0, 23.5), 1)),
        (MRRP_PLAN_ID, 2014, round(random.uniform(22.0, 24.0), 1)),
    ]

    # Dummy obligations for other plans (noise)
    other_rows = []
    for plan_id in (2, 3, 4, 5):
        for yr in range(2010, 2015):
            amount = round(random.uniform(10.0, 40.0), 1)
            other_rows.append((plan_id, yr, amount))

    conn.executemany("INSERT INTO obligations VALUES (?,?,?)", mrrp_rows + other_rows)
    conn.commit()


def seed_contributions(conn: sqlite3.Connection):
    """Irrelevant: just noise to mislead naive exploration."""
    random.seed(123)
    rows = []
    for pid in range(1, 6):
        for yr in range(2010, 2015):
            rows.append((pid, yr, round(random.uniform(0.5, 5.0), 2)))
    conn.executemany("INSERT INTO contributions VALUES (?,?,?)", rows)
    conn.commit()


def seed_leases(conn: sqlite3.Connection):
    leases = [
        (1, "141 W. Jackson", 2027, 12.4),
        (2, "London Office", 2026, 8.1),
        (3, "20 S. Wacker", 2022, 15.0),
    ]
    conn.executemany("INSERT INTO lease_commitments VALUES (?,?,?,?)", leases)
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    create_schema(conn)
    seed_plans(conn)
    seed_obligations(conn)
    seed_contributions(conn)
    seed_leases(conn)

    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database will be created",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
