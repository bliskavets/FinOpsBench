import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This **augmented** database generator builds on top of the minimal database
from step-2.  The goal here is to make the environment *harder* for an agent
by (1) normalising the schema, (2) introducing additional – mostly
irrelevant – data that may serve as distractors, and (3) forcing the agent to
perform several hops in order to arrive at the final answer.

Schema (ER diagram-ish)
=======================
companies (id PK, name TEXT, ticker TEXT)
exit_cost_cash_payments (id PK, company_id FK, year INTEGER, amount_millions INTEGER)
payment_notes (id PK, payment_id FK, note TEXT)               -- purely decorative
asset_impairment_charges (id PK, company_id FK, year INTEGER, amount_millions INTEGER)  -- distractor

Only the first two tables are strictly necessary to REACH the answer; the rest
are there to add noise.  We also insert data for a couple of additional
companies so that the agent must explicitly scope its queries to *PMI* rather
than blindly grab the first 2014/2015 numbers it sees.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_connection(path: str):
    if os.path.exists(path):
        os.remove(path)
    return sqlite3.connect(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL,
            ticker TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE exit_cost_cash_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE payment_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id INTEGER NOT NULL,
            note TEXT,
            FOREIGN KEY (payment_id) REFERENCES exit_cost_cash_payments(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_impairment_charges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    conn.commit()


def _insert_companies(conn: sqlite3.Connection):
    data = [
        ("Philip Morris International", "PMI"),
        ("Acme Corporation", "ACME"),
        ("Globex Corp", "GBX"),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO companies (name, ticker) VALUES (?, ?)", data)
    conn.commit()


def _company_id(conn: sqlite3.Connection, name_substring: str):
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM companies WHERE LOWER(name) LIKE ?",
        (f"%{name_substring.lower()}%",),
    )
    return cur.fetchone()[0]


def _insert_exit_cost_payments(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to get id of PMI (and others)
    pmi_id = _company_id(conn, "Philip Morris International")
    acme_id = _company_id(conn, "Acme")
    globex_id = _company_id(conn, "Globex")

    rows = [
        # PMI correct rows
        (pmi_id, 2013, 21),
        (pmi_id, 2014, 360),
        (pmi_id, 2015, 232),
        # Distractor rows for other firms
        (acme_id, 2014, 100),
        (acme_id, 2015, 120),
        (globex_id, 2014, 50),
    ]
    cur.executemany(
        "INSERT INTO exit_cost_cash_payments (company_id, year, amount_millions) VALUES (?,?,?)",
        rows,
    )
    conn.commit()

    # Populate payment_notes with some flavour text
    cur.execute("SELECT id, year FROM exit_cost_cash_payments")
    payment_rows = cur.fetchall()
    for pid, yr in payment_rows:
        cur.execute(
            "INSERT INTO payment_notes (payment_id, note) VALUES (?, ?)",
            (pid, f"Synthetic note for payment in {yr}"),
        )
    conn.commit()


def _insert_asset_impairment(conn: sqlite3.Connection):
    cur = conn.cursor()
    # random irrelevant data
    cur.execute("SELECT id FROM companies WHERE name<>?", ("Philip Morris International",))
    company_ids = [row[0] for row in cur.fetchall()]
    rows = []
    for cid in company_ids:
        for yr in (2013, 2014, 2015):
            rows.append((cid, yr, random.randint(10, 500)))
    cur.executemany(
        "INSERT INTO asset_impairment_charges (company_id, year, amount_millions) VALUES (?,?,?)",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to SQLite DB file"
    )
    args = parser.parse_args()

    conn = _create_connection(args.output)
    try:
        _create_schema(conn)
        _insert_companies(conn)
        _insert_exit_cost_payments(conn)
        _insert_asset_impairment(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
