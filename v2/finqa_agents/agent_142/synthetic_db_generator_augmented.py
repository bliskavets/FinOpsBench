import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version of the database generator builds a significantly
richer schema than the minimal one.  The goal is to add extra structure and
lots of irrelevant-but-plausible data so that an agent must follow a longer
reasoning chain (via the provided tools) to obtain the required numbers.

Schema (ER-style)
=================
Plan
    id          INTEGER PK
    name        TEXT            – unique, human readable
    category    TEXT            – e.g. "pension", "health", …

Period
    id          INTEGER PK
    label       TEXT            – e.g. "2019" or "2024-2028"
    start_year  INTEGER
    end_year    INTEGER

Payment
    id          INTEGER PK
    plan_id     INTEGER  – FK→Plan.id
    period_id   INTEGER  – FK→Period.id
    amount_mn   REAL     – amount in millions USD

ExchangeRate            (pure distraction)
    id          INTEGER PK
    year        INTEGER
    usd_to_eur  REAL

We also sprinkle in **dozens** of extra (plan, period) combinations that have
nothing to do with the final answer in order to raise the difficulty.
"""

TARGET_PLAN = "qualified defined benefit pension plans"
TARGET_AMOUNTS = {
    "2019": 2350.0,        # in millions USD
    "2024-2028": 13670.0,  # aggregate, millions USD
}

IRRELEVANT_PLANS = [
    "retiree medical and life insurance plans",
    "supplemental executive retirement plans",
    "401(k) employee savings plan",
    "post-retirement healthcare benefit trust",
    "non-qualified deferred compensation plan",
]

PERIOD_LABELS = [
    "2017", "2018", "2019", "2020", "2021", "2022", "2023",
    "2024-2028", "2029-2033",
]

def recreate_db(path: str) -> sqlite3.Connection:
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE Plan(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE Period(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,
            start_year INTEGER NOT NULL,
            end_year INTEGER NOT NULL
        );

        CREATE TABLE Payment(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL REFERENCES Plan(id),
            period_id INTEGER NOT NULL REFERENCES Period(id),
            amount_mn REAL NOT NULL,
            UNIQUE(plan_id, period_id)
        );

        -- Completely unrelated table, distraction only
        CREATE TABLE ExchangeRate(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            usd_to_eur REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_periods(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = []
    for label in PERIOD_LABELS:
        if "-" in label:
            start, end = label.split("-")
            start_year, end_year = int(start), int(end)
        else:
            start_year = end_year = int(label)
        rows.append((label, start_year, end_year))
    cur.executemany(
        "INSERT INTO Period(label, start_year, end_year) VALUES (?,?,?)",
        rows,
    )
    conn.commit()


def get_period_id(conn: sqlite3.Connection, label: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM Period WHERE label = ?", (label,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Period '{label}' not found in DB – bug in generator.")
    return row[0]


def insert_plan(conn: sqlite3.Connection, name: str, category: str):
    conn.execute("INSERT OR IGNORE INTO Plan(name, category) VALUES (?,?)", (name, category))
    conn.commit()


def get_plan_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM Plan WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Plan '{name}' not found – generator logic error.")
    return row[0]


def populate_payments(conn: sqlite3.Connection):
    """Insert both the target rows *and* lots of noise rows."""
    # First, ensure all plan names exist in Plan table
    insert_plan(conn, TARGET_PLAN, "pension")
    for p in IRRELEVANT_PLANS:
        insert_plan(conn, p, random.choice(["pension", "health", "other"]))

    # Insert target amounts exactly
    t_plan_id = get_plan_id(conn, TARGET_PLAN)
    cur = conn.cursor()
    for label, amount in TARGET_AMOUNTS.items():
        period_id = get_period_id(conn, label)
        cur.execute(
            "INSERT INTO Payment(plan_id, period_id, amount_mn) VALUES (?,?,?)",
            (t_plan_id, period_id, amount),
        )

    # Add irrelevant payment data
    period_ids = [get_period_id(conn, l) for l in PERIOD_LABELS]
    noise_rows = []
    for plan in IRRELEVANT_PLANS:
        plan_id = get_plan_id(conn, plan)
        for pid in period_ids:
            # fabricate a semi-plausible amount in the range 50-15000
            amount = round(random.uniform(50.0, 15000.0), 2)
            noise_rows.append((plan_id, pid, amount))
    # Shuffle to avoid any ordering clues
    random.shuffle(noise_rows)
    cur.executemany(
        "INSERT OR IGNORE INTO Payment(plan_id, period_id, amount_mn) VALUES (?,?,?)",
        noise_rows,
    )
    conn.commit()


def populate_exchange_rates(conn: sqlite3.Connection):
    cur = conn.cursor()
    for yr in range(2017, datetime.now().year + 1):
        rate = round(random.uniform(0.8, 1.2), 4)
        cur.execute("INSERT INTO ExchangeRate(year, usd_to_eur) VALUES (?,?)", (yr, rate))
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="path to sqlite file")
    args = parser.parse_args()

    conn = recreate_db(args.output)
    try:
        create_schema(conn)
        populate_periods(conn)
        populate_payments(conn)
        populate_exchange_rates(conn)  # pure noise but realistic
    finally:
        conn.close()


if __name__ == "__main__":
    main()
