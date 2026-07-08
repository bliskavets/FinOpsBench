"""synthetic_db_generator_augmented.py
-----------------------------------------------------------------------
Creates an *augmented* SQLite database that models Union Pacific’s share
repurchase activity and the employee-attested-share footnote in more depth
than the minimal seed database.  The extra structure and data are meant to
complicate the reasoning path for autonomous agents, while preserving a
clean deterministic route to the correct answer (8.7 %).

Schema (overview)
=================
quarters
    id              INTEGER  PK
    label           TEXT     UNIQUE  -- e.g. "Q4 2007"
    year            INTEGER
    quarter_number  INTEGER  -- 1‥4
    start_date      TEXT     -- ISO date string
    end_date        TEXT

repurchase_plans
    id              INTEGER PK
    plan_name       TEXT UNIQUE
    authorised_shares INTEGER   -- plan capacity
    start_date      TEXT
    end_date        TEXT

share_repurchases
    id              INTEGER PK
    repurchase_date TEXT   -- ISO date, one per transaction (we model end-of-month)
    shares_purchased INTEGER
    avg_price_paid  REAL
    via_plan        INTEGER  -- Boolean 0/1
    plan_id         INTEGER  FK→repurchase_plans.id

employees           -- not needed for the answer, present for noise
    id              INTEGER PK
    name            TEXT

employee_attested_events
    id              INTEGER PK
    employee_id     INTEGER  FK→employees.id
    quarter_id      INTEGER  FK→quarters.id
    shares_attested INTEGER
    reason          TEXT     -- option_exercise / tax_withholding / …

The numerator (employee-attested shares) can be obtained by summing
`shares_attested` for all events whose `quarter_id` maps to "Q4 2007".  The
denominator (total shares repurchased in the quarter) can be derived by
summing `shares_purchased` in *share_repurchases* whose `repurchase_date`
falls within the Q4-2007 date range.
-----------------------------------------------------------------------"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Dict, Tuple, List

###############################################################################
# Constants
###############################################################################
DEFAULT_DB_NAME = "synthetic_finance.db"

###############################################################################
# Helper functions
###############################################################################

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Quarter dimension table -------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarters (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            label           TEXT UNIQUE NOT NULL,
            year            INTEGER NOT NULL,
            quarter_number  INTEGER NOT NULL CHECK(quarter_number BETWEEN 1 AND 4),
            start_date      TEXT NOT NULL,   -- ISO 8601 YYYY-MM-DD
            end_date        TEXT NOT NULL
        );
        """
    )

    # Repurchase authorisation plans -----------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_plans (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name          TEXT UNIQUE NOT NULL,
            authorised_shares  INTEGER,
            start_date         TEXT,
            end_date           TEXT
        );
        """
    )

    # Individual repurchase transactions -------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            repurchase_date  TEXT NOT NULL,         -- ISO date (we use month end)
            shares_purchased INTEGER NOT NULL,
            avg_price_paid   REAL,
            via_plan         INTEGER DEFAULT 1,     -- Boolean 0/1
            plan_id          INTEGER,
            FOREIGN KEY(plan_id) REFERENCES repurchase_plans(id)
        );
        """
    )

    # Generic employee list (for noise) --------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT
        );
        """
    )

    # Detailed breakdown of attested shares ----------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_attested_events (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id      INTEGER NOT NULL,
            quarter_id       INTEGER NOT NULL,
            shares_attested  INTEGER NOT NULL,
            reason           TEXT,
            FOREIGN KEY(employee_id) REFERENCES employees(id),
            FOREIGN KEY(quarter_id)  REFERENCES quarters(id)
        );
        """
    )

    conn.commit()


###############################################################################
# Data population
###############################################################################

def insert_quarters(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert a small set of quarter dimension rows and return mapping label→id."""
    cur = conn.cursor()

    quarter_rows: List[Tuple[str, int, int, str, str]] = [
        ("Q1 2007", 2007, 1, "2007-01-01", "2007-03-31"),
        ("Q2 2007", 2007, 2, "2007-04-01", "2007-06-30"),
        ("Q3 2007", 2007, 3, "2007-07-01", "2007-09-30"),
        ("Q4 2007", 2007, 4, "2007-10-01", "2007-12-31"),
        ("Q1 2008", 2008, 1, "2008-01-01", "2008-03-31"),  # noise
    ]

    cur.executemany(
        """
        INSERT OR IGNORE INTO quarters (label, year, quarter_number, start_date, end_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        quarter_rows,
    )
    conn.commit()

    # Build mapping
    cur.execute("SELECT id, label FROM quarters;")
    mapping: Dict[str, int] = {label: q_id for q_id, label in cur.fetchall()}
    return mapping


def insert_repurchase_plan(conn: sqlite3.Connection) -> int:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR IGNORE INTO repurchase_plans
            (plan_name, authorised_shares, start_date, end_date)
        VALUES
            ('2007 Buy-back Programme', 20000000, '2007-01-30', '2009-12-31');
        """
    )
    conn.commit()
    # Fetch id
    cur.execute("SELECT id FROM repurchase_plans WHERE plan_name = '2007 Buy-back Programme';")
    plan_id = cur.fetchone()[0]
    return plan_id


def insert_share_repurchases(conn: sqlite3.Connection, plan_id: int) -> None:
    cur = conn.cursor()

    # Core months for the task (Q4-2007)
    primary_rows = [
        ("2007-10-31",  99_782, 128.78, 1, plan_id),
        ("2007-11-30", 540_294, 124.70, 1, plan_id),
        ("2007-12-31",1_986_078,128.53, 1, plan_id),
    ]

    # Additional noise – other months/years ----------------------------------
    noise_rows = [
        ("2007-01-31", 150_000, 110.00, 1, plan_id),
        ("2007-02-28", 130_000, 111.00, 1, plan_id),
        ("2008-03-31", 400_000, 130.50, 1, plan_id),
    ]

    cur.executemany(
        """
        INSERT INTO share_repurchases (
            repurchase_date, shares_purchased, avg_price_paid, via_plan, plan_id)
        VALUES (?, ?, ?, ?, ?);
        """,
        primary_rows + noise_rows,
    )
    conn.commit()


def insert_employees(conn: sqlite3.Connection) -> Dict[str, int]:
    cur = conn.cursor()
    employees = ["Alice", "Bob", "Charlie", "Dana"]
    cur.executemany("INSERT OR IGNORE INTO employees (name) VALUES (?);", [(e,) for e in employees])
    conn.commit()

    cur.execute("SELECT id, name FROM employees;")
    return {name: emp_id for emp_id, name in cur.fetchall()}


def insert_attested_events(conn: sqlite3.Connection, q_map: Dict[str, int], emp_map: Dict[str, int]) -> None:
    cur = conn.cursor()

    # The factual breakdown for Q4-2007 --------------------------------------
    events_q4_2007 = [
        (emp_map["Alice"],   q_map["Q4 2007"], 100_000, "stock_option_exercise"),
        (emp_map["Bob"],     q_map["Q4 2007"],  80_000, "tax_withholding"),
        (emp_map["Charlie"], q_map["Q4 2007"],  48_354, "retention_share_vesting"),
    ]

    # Noise: events in other quarters ----------------------------------------
    noise_events = [
        (emp_map["Dana"],    q_map["Q3 2007"],  30_000, "stock_option_exercise"),
        (emp_map["Alice"],   q_map["Q1 2008"],  50_000, "tax_withholding"),
    ]

    cur.executemany(
        """
        INSERT INTO employee_attested_events (employee_id, quarter_id, shares_attested, reason)
        VALUES (?, ?, ?, ?);
        """,
        events_q4_2007 + noise_events,
    )
    conn.commit()

###############################################################################
# Orchestrator
###############################################################################

def build_augmented_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # Ensure clean slate / idempotency

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        q_map = insert_quarters(conn)
        plan_id = insert_repurchase_plan(conn)
        insert_share_repurchases(conn, plan_id)
        emp_map = insert_employees(conn)
        insert_attested_events(conn, q_map, emp_map)
    finally:
        conn.close()


###############################################################################
# CLI
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the Union Pacific share-repurchase scenario.")
    parser.add_argument("--output", default=DEFAULT_DB_NAME, help="Path for the SQLite DB file (default: synthetic_finance.db)")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_augmented_database(db_path)
    print(f"Augmented synthetic DB written to {db_path.resolve()}")


if __name__ == "__main__":
    main()