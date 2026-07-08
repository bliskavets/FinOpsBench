import argparse
import os
import sqlite3
from datetime import date, timedelta
import random

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This version builds on the minimal schema created in the initial phase but
intentionally makes the environment richer and noisier.  The information
required to answer the question is still present, however it is spread across
multiple tables and surrounded by additional, potentially distracting data.

Schema (overview)
=================
1. companies
   id             INTEGER  PK
   name           TEXT

2. credit_facilities  (one row per facility)
   id             INTEGER  PK
   company_id     INTEGER  FK -> companies(id)
   facility_code  TEXT      -- short unique code e.g. "CF2021AUG"
   description    TEXT      -- human-readable name
   currency       TEXT      -- e.g. "USD"
   total_commitment_million INTEGER -- commitment in millions of the currency
   start_date     TEXT      -- YYYY-MM-DD
   maturity_date  TEXT      -- YYYY-MM-DD
   is_active      INTEGER   -- 1 = active, 0 = inactive (history / cancelled)

3. loc_rules  (letter-of-credit sub-limits for each facility)
   id             INTEGER  PK
   facility_id    INTEGER  FK -> credit_facilities(id)
   max_loc_pct    INTEGER  -- integer percentage of commitment that may be issued as LOC
   notes          TEXT
   effective_date TEXT      -- rule effective since this date

4. loans_drawn  (irrelevant noise – draws under each facility)
   id             INTEGER  PK
   facility_id    INTEGER  FK
   draw_date      TEXT
   amount_million INTEGER   -- amount drawn in millions

Only a subset of these data are useful to obtain the required 50 % of
150 million figure.  The rest exists solely to increase the search space.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS credit_facilities (
            id                       INTEGER PRIMARY KEY,
            company_id               INTEGER NOT NULL,
            facility_code            TEXT NOT NULL UNIQUE,
            description              TEXT NOT NULL,
            currency                 TEXT NOT NULL,
            total_commitment_million INTEGER NOT NULL,
            start_date               TEXT NOT NULL,
            maturity_date            TEXT NOT NULL,
            is_active                INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE IF NOT EXISTS loc_rules (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER NOT NULL,
            max_loc_pct     INTEGER NOT NULL,
            notes           TEXT,
            effective_date  TEXT NOT NULL,
            FOREIGN KEY(facility_id) REFERENCES credit_facilities(id)
        );

        CREATE TABLE IF NOT EXISTS loans_drawn (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER NOT NULL,
            draw_date       TEXT NOT NULL,
            amount_million  INTEGER NOT NULL,
            FOREIGN KEY(facility_id) REFERENCES credit_facilities(id)
        );
        """
    )
    conn.commit()


def insert_company(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("INSERT INTO companies(name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid


def insert_facility(conn: sqlite3.Connection,
                    company_id: int,
                    code: str,
                    desc: str,
                    currency: str,
                    commitment: int,
                    start: str,
                    maturity: str,
                    active: bool) -> int:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO credit_facilities (
            company_id, facility_code, description, currency,
            total_commitment_million, start_date, maturity_date, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            company_id,
            code,
            desc,
            currency,
            commitment,
            start,
            maturity,
            1 if active else 0,
        ),
    )
    conn.commit()
    return cur.lastrowid


def insert_loc_rule(conn: sqlite3.Connection, facility_id: int, pct: int, note: str, eff_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO loc_rules (facility_id, max_loc_pct, notes, effective_date)
        VALUES (?, ?, ?, ?)
        """,
        (facility_id, pct, note, eff_date),
    )
    conn.commit()


def insert_random_draws(conn: sqlite3.Connection, facility_id: int, num_draws: int):
    cur = conn.cursor()
    today = date.today()
    for _ in range(num_draws):
        random_days = random.randint(1, 730)
        draw_date = today - timedelta(days=random_days)
        amount = random.randint(1, 30)  # millions
        cur.execute(
            "INSERT INTO loans_drawn (facility_id, draw_date, amount_million) VALUES (?, ?, ?)",
            (facility_id, draw_date.isoformat(), amount),
        )
    conn.commit()

# --------------------------------------------------------------------------------------
# Data population
# --------------------------------------------------------------------------------------


def populate_data(conn: sqlite3.Connection):
    # --- Primary company -------------------------------------------------------------
    entergy_tx_id = insert_company(conn, "Entergy Texas, Inc.")

    # Correct facility (needed for the answer) ----------------------------------------
    aug21_facility_id = insert_facility(
        conn,
        entergy_tx_id,
        "CF2021AUG",
        "August 2021 Credit Facility",
        "USD",
        150,                        # total commitment (millions)
        "2016-08-01",
        "2021-08-31",
        True,
    )
    insert_loc_rule(
        conn,
        aug21_facility_id,
        50,                         # 50 %
        "LOC sub-limit as per Section 2.03(b)",
        "2016-08-01",
    )
    insert_random_draws(conn, aug21_facility_id, 4)

    # Additional/decoy facilities -----------------------------------------------------
    facilities_info = [
        ("CF2024MAR", "March 2024 Credit Facility", 200, "2019-03-15", "2024-03-14", 40),
        ("CF2025DEC", "December 2025 Revolver", 350, "2020-12-01", "2025-12-31", 35),
        ("CF2021AUG_B", "August 2021 Revolver B", 75, "2017-08-01", "2021-08-31", 60),
        ("CF2020JAN", "January 2020 Bridge Facility", 100, "2019-01-05", "2020-01-05", 50),
    ]

    for code, desc, commit, start, maturity, pct in facilities_info:
        fid = insert_facility(
            conn,
            entergy_tx_id,
            code,
            desc,
            "USD",
            commit,
            start,
            maturity,
            True,
        )
        insert_loc_rule(conn, fid, pct, "Standard LOC limit", start)
        insert_random_draws(conn, fid, random.randint(2, 6))

    # Historical inactive facility ----------------------------------------------------
    old_id = insert_facility(
        conn,
        entergy_tx_id,
        "CF2014NOV",
        "November 2014 Facility (Retired)",
        "USD",
        120,
        "2010-11-15",
        "2014-11-15",
        False,
    )
    insert_loc_rule(conn, old_id, 55, "Final amendment prior to termination", "2012-06-30")

# --------------------------------------------------------------------------------------
# Entrypoint
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create (will be overwritten).",
    )
    args = parser.parse_args()

    # Start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
