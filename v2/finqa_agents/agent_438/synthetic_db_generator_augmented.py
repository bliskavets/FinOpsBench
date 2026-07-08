import argparse
import os
import random
import sqlite3
from datetime import datetime

"""-----------------------------------------------------------------------------
Augmented Synthetic DB Generator
-------------------------------------------------------------------------------
This script creates a richer SQLite database than the minimal version.  The goal
is to force an agent to perform multi-hop reasoning to locate the information
required to answer the question:

    "what value of debt in thousands will mature between 2009 and 2011?"

Key ideas for augmentation
-------------------------
1.   Debt maturities are no longer stored in a single flat table.  Instead they
     live inside a two-table parent/child structure (`debt_maturity_schedule` ↔
     `maturity_entry`).  The relevant schedule has `schedule_id = 1`.
2.   Additional, irrelevant schedules are inserted so that naïve iterations over
     tables return distracting rows.
3.   Extra domain-flavoured tables (`bond_issue`, `cash_flow_projection`) are
     added that are **not** needed to answer the question but increase schema
     complexity.
4.   Noise rows are generated with randomised amounts/years to act as traps.
-------------------------------------------------------------------------------"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# -------------------------------------------------------
# Helper functions
# -------------------------------------------------------

def ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def connect(db_path: str) -> sqlite3.Connection:
    """Create (or open) the SQLite database with foreign keys enabled."""
    ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# -------------------------------------------------------
# Schema initialisation
# -------------------------------------------------------

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that groups individual maturity entries under a logical schedule
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturity_schedule (
            schedule_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            created_at  TEXT NOT NULL
        )
        """
    )

    # Child table that holds year/amount pairs linked to a schedule
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS maturity_entry (
            entry_id    INTEGER PRIMARY KEY,
            schedule_id INTEGER NOT NULL REFERENCES debt_maturity_schedule(schedule_id),
            year        INTEGER NOT NULL,
            amount      INTEGER NOT NULL  -- in thousands of dollars
        )
        """
    )

    # Irrelevant but realistic extra tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bond_issue (
            bond_id      INTEGER PRIMARY KEY,
            bond_name    TEXT,
            issuer       TEXT,
            face_value   INTEGER,
            coupon_rate  REAL,
            maturity_year INTEGER
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_projection (
            projection_id INTEGER PRIMARY KEY,
            year          INTEGER,
            scenario      TEXT,
            projected_cf  REAL
        )
        """
    )

    conn.commit()


# -------------------------------------------------------
# Data population helpers
# -------------------------------------------------------

def insert_debt_maturity_schedules(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Clear existing data if rerun
    cur.execute("DELETE FROM maturity_entry")
    cur.execute("DELETE FROM debt_maturity_schedule")

    # Schedule 1 — this holds the *actual* figures from the scenario
    cur.execute(
        "INSERT INTO debt_maturity_schedule(schedule_id, description, created_at) VALUES (?, ?, ?)",
        (1, "Entergy Corp. Long-Term Debt Maturities (excl. leases)", datetime.utcnow().isoformat()),
    )

    relevant_data = [
        (2009, 516_019),
        (2010, 763_036),
        (2011, 897_367),
        (2012, 3_625_459),
        (2013, 579_461),
    ]
    cur.executemany(
        "INSERT INTO maturity_entry(schedule_id, year, amount) VALUES (1, ?, ?)",
        relevant_data,
    )

    # Schedule 2 — an irrelevant schedule with randomised numbers
    cur.execute(
        "INSERT INTO debt_maturity_schedule(schedule_id, description, created_at) VALUES (?, ?, ?)",
        (2, "Merchant Banking Division – Structured Notes", datetime.utcnow().isoformat()),
    )

    noise_years = list(range(2007, 2015))
    noise_data = [
        (2, y, random.randint(100_000, 5_000_000)) for y in noise_years
    ]
    cur.executemany(
        "INSERT INTO maturity_entry(schedule_id, year, amount) VALUES (?, ?, ?)",
        noise_data,
    )

    conn.commit()


def insert_bond_issues(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DELETE FROM bond_issue")

    sample_issues = [
        (1, "Pollution Control Rev Bond Series-A", "Entergy Arkansas", 200_000, 4.1, 2032),
        (2, "First Mortgage Bond 5.0%", "Entergy Louisiana", 500_000, 5.0, 2040),
        (3, "Environmental Rev Bond", "Entergy Texas", 150_000, 3.8, 2030),
    ]
    cur.executemany(
        "INSERT INTO bond_issue VALUES (?, ?, ?, ?, ?, ?)",
        sample_issues,
    )
    conn.commit()


def insert_cash_flow_projections(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DELETE FROM cash_flow_projection")

    projections = [
        (1, 2023, "base", 1_200_000.0),
        (2, 2023, "stress", 950_000.0),
        (3, 2024, "base", 1_300_000.0),
        (4, 2024, "stress", 1_050_000.0),
        (5, 2025, "base", 1_400_000.0),
    ]
    cur.executemany("INSERT INTO cash_flow_projection VALUES (?, ?, ?, ?)", projections)
    conn.commit()


# -------------------------------------------------------
# Main build routine
# -------------------------------------------------------

def build_database(db_path: str):
    conn = connect(db_path)
    try:
        init_schema(conn)
        insert_debt_maturity_schedules(conn)
        insert_bond_issues(conn)
        insert_cash_flow_projections(conn)
    finally:
        conn.close()


# -------------------------------------------------------
# CLI entry-point
# -------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help=f"Path to the SQLite database file to create (default: {DB_DEFAULT_PATH})",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
