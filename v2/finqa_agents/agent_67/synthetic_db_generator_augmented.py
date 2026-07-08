import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Synthetic DB (Augmented) Generator
###############################################################################
# The *augmented* version of the DB is intentionally more elaborate than the
# minimal DB created in ``synthetic_db_generator.py``.  The schema is
# normalised into multiple related tables and contains additional, irrelevant
# data meant to increase the reasoning/search space for an agent.
#
# The target information (operating-lease cash-flow split across several time
# buckets) is still present, but it now lives two hops away:
#   obligations  ──┐            (1) locate obligation_id for “operating leases”
#                  └─▶ obligation_payments        (2) sum / fetch bucket values
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _execute_script(conn: sqlite3.Connection, script: str) -> None:
    """Execute a multiline SQL script (DDL / DML)."""
    cur = conn.cursor()
    cur.executescript(script)


def _insert_many(conn: sqlite3.Connection, query: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(query, rows)


# ---------------------------------------------------------------------------
# Data to seed the DB with
# ---------------------------------------------------------------------------
PERIODS = [
    (1, "less_than_1_year"),
    (2, "one_to_three_years"),
    (3, "three_to_five_years"),
    (4, "more_than_five_years"),
]

OBLIGATION_TYPES = [
    (1, "operating leases"),
    (2, "capital leases"),          # decoy obligation
    (3, "purchase obligations"),    # decoy obligation
    (4, "asset retirement"),        # completely irrelevant
]

# Amounts are expressed in *thousands* to be consistent with scenario wording.
OPERATING_LEASE_AMOUNTS = {
    "less_than_1_year": 5320,
    "one_to_three_years": 10410,
    "three_to_five_years": 9371,
    "more_than_five_years": 12798,
}

CAPITAL_LEASE_AMOUNTS = {
    "less_than_1_year": 1200,
    "one_to_three_years": 2400,
    "three_to_five_years": 3600,
    "more_than_five_years": 4800,
}

PURCHASE_OB_AMOUNTS = {
    "less_than_1_year": 8000,
    "one_to_three_years": 9100,
    "three_to_five_years": 10200,
    "more_than_five_years": 13000,
}

# Map obligation_id -> dict(period -> amount)
OBLIGATION_PAYMENTS_DATA = {
    1: OPERATING_LEASE_AMOUNTS,
    2: CAPITAL_LEASE_AMOUNTS,
    3: PURCHASE_OB_AMOUNTS,
    # obligation_id 4 intentionally left out (no scheduled cash flows)
}

# Additional decoy table – details of real-estate leases (never required).
FACILITIES = [
    (1, "San Diego Warehouse", "USA", 6000),
    (2, "Tokyo Office", "Japan", 4500),
    (3, "Singapore Lab", "Singapore", 7500),
]


# ---------------------------------------------------------------------------
# Main generator logic
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str = DB_DEFAULT_PATH):
    """Create an augmented SQLite DB containing the contractual-obligation data."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    # Enable FK constraints
    conn.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    schema_sql = """
    -- Master table for period categories
    CREATE TABLE periods (
        id INTEGER PRIMARY KEY,
        period_code TEXT UNIQUE NOT NULL
    );

    -- Obligation type master
    CREATE TABLE obligations (
        id INTEGER PRIMARY KEY,
        obligation_name TEXT UNIQUE NOT NULL
    );

    -- Normalised payment schedule
    CREATE TABLE obligation_payments (
        id INTEGER PRIMARY KEY,
        obligation_id INTEGER NOT NULL,
        period_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        FOREIGN KEY (obligation_id) REFERENCES obligations(id),
        FOREIGN KEY (period_id) REFERENCES periods(id)
    );

    -- Completely irrelevant table to mislead an inattentive agent
    CREATE TABLE facilities (
        id INTEGER PRIMARY KEY,
        facility_name TEXT,
        country TEXT,
        square_feet INTEGER
    );
    """

    _execute_script(conn, schema_sql)

    # ------------------------------------------------------------------
    # Seed dimension tables
    # ------------------------------------------------------------------
    _insert_many(conn, "INSERT INTO periods (id, period_code) VALUES (?, ?);", PERIODS)
    _insert_many(conn, "INSERT INTO obligations (id, obligation_name) VALUES (?, ?);", OBLIGATION_TYPES)
    _insert_many(conn, "INSERT INTO facilities VALUES (?, ?, ?, ?);", FACILITIES)

    # ------------------------------------------------------------------
    # Seed fact table – obligation_payments
    # ------------------------------------------------------------------
    payment_rows: List[Tuple[int, int, int]] = []  # (obligation_id, period_id, amount)
    for obl_id, mapping in OBLIGATION_PAYMENTS_DATA.items():
        for period_id, period_code in PERIODS:
            if period_code in mapping:
                amount = mapping[period_code]
                payment_rows.append((obl_id, period_id, amount))

    _insert_many(
        conn,
        "INSERT INTO obligation_payments (obligation_id, period_id, amount) VALUES (?, ?, ?);",
        payment_rows,
    )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at {db_path}")


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Output path for the SQLite DB file")
    args = parser.parse_args()

    create_augmented_database(args.output)
