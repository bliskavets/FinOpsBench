import argparse
import sqlite3
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a *more elaborate* SQLite database than the one used in the
baseline environment.  The goal is to increase the number of indirections an
agent must traverse in order to arrive at the correct answer while still
keeping the ground-truth information intact.

High-level design
=================
We model stock-based compensation activity at the **plan** level.  Each plan can
have many activities (grant, vest, forfeit, etc.).  The information required to
answer the question – the forfeiture that corresponds to the *Deferred Stock
Unit Plan* for the year under review – is now hidden among many other plans and
extraneous activities.

Schema
------
1. plans
    plan_id     INTEGER PRIMARY KEY AUTOINCREMENT
    plan_name   TEXT UNIQUE NOT NULL                -- e.g. "Deferred Stock Unit Plan"

2. plan_activity
    activity_id   INTEGER PRIMARY KEY AUTOINCREMENT
    plan_id       INTEGER NOT NULL                  -- FK → plans.plan_id
    activity_type TEXT NOT NULL                     -- e.g. "forfeited", "granted"
    units_raw     TEXT NOT NULL                     -- mirrors disclosure, e.g. "-3 ( 3 )"
    fair_value_raw TEXT NOT NULL                    -- e.g. "28.99"
    disclosure_year INTEGER NOT NULL                -- allows multiple years / confusion

Foreign keys are enabled so that orphaned rows are impossible.
"""

def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    # Enable FK enforcement (off by default in SQLite)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_activity (
            activity_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id         INTEGER NOT NULL,
            activity_type   TEXT NOT NULL,
            units_raw       TEXT NOT NULL,
            fair_value_raw  TEXT NOT NULL,
            disclosure_year INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id) ON DELETE CASCADE
        );
        """
    )

    con.commit()


def insert_plans(con: sqlite3.Connection) -> List[Tuple[int, str]]:
    """Insert a roster of plans and return a list of (plan_id, plan_name)."""
    plans = [
        "Deferred Stock Unit Plan",          # ← contains the *correct* forfeiture entry
        "Restricted Unit Plan 2010",
        "Subsidiary Stock Plan",
        "Phantom Stock Appreciation Plan",
    ]
    cur = con.cursor()
    for name in plans:
        cur.execute("INSERT OR IGNORE INTO plans (plan_name) VALUES (?);", (name,))
    con.commit()

    cur.execute("SELECT plan_id, plan_name FROM plans;")
    return cur.fetchall()


def insert_activities(con: sqlite3.Connection, plans: List[Tuple[int, str]]) -> None:
    """Populate each plan with a mixture of activities.  Only one entry – the
    forfeiture for the *Deferred Stock Unit Plan* in 2013 – is relevant to the
    question.  The rest are noise meant to mislead a naïve agent.
    """

    def add(plan_name: str, rows: List[Tuple[str, str, str, int]]):
        """Convenience helper to insert rows for a particular plan."""
        plan_id = next(pid for pid, nm in plans if nm == plan_name)
        con.executemany(
            """
            INSERT INTO plan_activity (plan_id, activity_type, units_raw, fair_value_raw, disclosure_year)
            VALUES (?,?,?,?,?);
            """,
            [(plan_id, atype, units, fv, year) for atype, units, fv, year in rows],
        )

    # 1. Deferred Stock Unit Plan  – includes the ROW WE CARE ABOUT (year 2013)
    add(
        "Deferred Stock Unit Plan",
        [
            ("non-vested at beginning of year", "309", "25.08", 2013),
            ("granted", "2014", "2014", 2013),
            ("vested", "-306 ( 306 )", "25.04", 2013),
            ("forfeited", "-3 ( 3 )", "28.99", 2013),   # ← correct row
            ("non-vested at end of year", "2014", "$ 2014", 2013),
            # Older year – distraction
            ("forfeited", "-8 ( 8 )", "19.12", 2012),
        ],
    )

    # 2. Restricted Unit Plan 2010 – lots of irrelevant noise
    add(
        "Restricted Unit Plan 2010",
        [
            ("granted", "150", "30.00", 2010),
            ("forfeited", "-12 ( 12 )", "15.55", 2011),
            ("vested", "-50 ( 50 )", "29.10", 2012),
        ],
    )

    # 3. Subsidiary Stock Plan – more noise
    add(
        "Subsidiary Stock Plan",
        [
            ("granted", "75", "18.00", 2013),
            ("forfeited", "-5 ( 5 )", "17.50", 2013),
        ],
    )

    # 4. Phantom Stock Appreciation Plan – filler data
    add(
        "Phantom Stock Appreciation Plan",
        [
            ("granted", "200", "12.25", 2014),
            ("vested", "-40 ( 40 )", "13.00", 2015),
        ],
    )

    con.commit()


def generate_database(path: str) -> None:
    # Remove any existing database to keep runs idempotent in CI
    if os.path.exists(path):
        os.remove(path)

    con = sqlite3.connect(path)
    try:
        create_schema(con)
        plans = insert_plans(con)
        insert_activities(con, plans)
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination file for the generated SQLite database.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
