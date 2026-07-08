import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script **re-creates** the baseline `synthetic_finance.db` file but
extends it with a richer schema and plenty of additional – mostly
irrelevant – data so that the reasoning path from *coupon & principal →
interest* is now several hops long and surrounded by noise.

Schema (overview)
-----------------
1. issuances
    id              INTEGER  PK
    issuance_date   TEXT     ISO date (YYYY-MM-DD)
    description     TEXT

2. coupons
    id              INTEGER  PK
    rate_pct        REAL     e.g. 3.25
    fixed           INTEGER  1 = fixed, 0 = floating (for flavour)

3. notes
    id              INTEGER  PK
    issuance_id     INTEGER  FK → issuances(id)
    principal_mn    REAL     Principal amount in millions
    coupon_id       INTEGER  FK → coupons(id)
    term_years      INTEGER
    note_type       TEXT     (public, 144a, private, etc.)

4. call_schedules (NOT NEEDED for the task but adds noise)
    id              INTEGER  PK
    note_id         INTEGER  FK → notes(id)
    call_date       TEXT
    call_price_pct  REAL

The *only* record ultimately required to answer the question is the note
with coupon 3.25 % that belongs to the January 2016 issuance (principal
= 400 mn).  Everything else exists to mislead a careless agent.
"""

# ---------------------------------------------------------------------
# Helper functions for synthetic data generation
# ---------------------------------------------------------------------

def date_str(dt):
    return dt.strftime("%Y-%m-%d")


def insert_many(cur, sql, rows):
    cur.executemany(sql, rows)

# ---------------------------------------------------------------------
# Core creation logic
# ---------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        PRAGMA foreign_keys = ON;
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS issuances (
            id INTEGER PRIMARY KEY,
            issuance_date TEXT NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY,
            rate_pct REAL NOT NULL,
            fixed INTEGER NOT NULL CHECK (fixed IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY,
            issuance_id INTEGER NOT NULL REFERENCES issuances(id),
            principal_mn REAL NOT NULL,
            coupon_id INTEGER NOT NULL REFERENCES coupons(id),
            term_years INTEGER NOT NULL,
            note_type TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS call_schedules (
            id INTEGER PRIMARY KEY,
            note_id INTEGER NOT NULL REFERENCES notes(id),
            call_date TEXT NOT NULL,
            call_price_pct REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Coupons ─ include noise coupons too
    coupon_rows = [
        (1, 2.00, 1),   # 2.00 % fixed
        (2, 3.25, 1),   # 3.25 % fixed  ← relevant
        (3, 4.50, 1),
        (4, 1.75, 1),
        (5, 2.85, 0),   # floating
        (6, 6.00, 1),
    ]
    insert_many(cur, "INSERT INTO coupons (id, rate_pct, fixed) VALUES (?,?,?);", coupon_rows)

    # 2. Issuances ─ the January 2016 one plus some distractions
    issuances_rows = [
        (1, "2016-01-15", "Dual-tranche January 2016 issuance"),  # ← relevant
        (2, "2015-06-10", "Series B notes"),
        (3, "2017-09-25", "Autumn 2017 private placement"),
    ]
    insert_many(cur, "INSERT INTO issuances (id, issuance_date, description) VALUES (?,?,?);", issuances_rows)

    # 3. Notes ─ populate with many notes; only id 2 matches 3.25 %
    notes_rows = [
        # id, issuance_id, principal_mn, coupon_id, term_years, note_type
        (1, 1, 400.0, 1, 3, "public"),   # 2.00 %, 3-year
        (2, 1, 400.0, 2, 7, "public"),   # 3.25 %, 7-year ← target
        (3, 2, 250.0, 3, 10, "144a"),    # distraction
        (4, 2, 150.0, 4, 5, "private"),  # distraction
        (5, 3, 600.0, 5, 30, "public"),  # floating-rate, distraction
        (6, 3, 100.0, 6, 2, "other"),    # high-yield, distraction
    ]
    insert_many(cur, "INSERT INTO notes (id, issuance_id, principal_mn, coupon_id, term_years, note_type) VALUES (?,?,?,?,?,?);", notes_rows)

    # 4. Call schedules ─ purely for noise; none required for solution
    random.seed(42)
    call_rows = []
    for note_id in range(1, 7):
        dt = datetime(2021, 1, 15) + timedelta(days=random.randint(0, 365))
        call_rows.append((None, note_id, date_str(dt), round(random.uniform(100, 110), 2)))
    insert_many(cur, "INSERT INTO call_schedules (id, note_id, call_date, call_price_pct) VALUES (?,?,?,?);", call_rows)

    conn.commit()

# ---------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Target SQLite DB path")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
