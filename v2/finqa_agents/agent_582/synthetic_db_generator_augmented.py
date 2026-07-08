#!/usr/bin/env python
"""synthetic_db_generator_augmented.py
---------------------------------------------------------------------
A more sophisticated synthetic‐finance SQLite database generator that
builds on the minimal version used in the earlier steps.  The goals of
this augmented database are:

1.  Introduce additional tables and relational structure so that an
    agent can no longer answer the target question with a single simple
    query over one flat table.
2.  Populate the schema with realistic – yet mostly irrelevant – data
    for multiple companies and for many commitment types / fiscal years
    in order to increase the search space and potential for distraction
    ("decoy" data).
3.  Preserve a clean, reliable path to the ground-truth answer for the
    specific company ("NIKE, Inc.") and commitment type ("capital
    leases"), thus keeping the task solvable but multi-hop.

The key idea is to normalise the previous single table into three core
entities (companies, commitment_types and commitment_schedules) and add
supplementary tables that are *not* required for the answer but look
enticing (e.g. rating_history, covenant_limits).  Tools built on top of
this DB will expose only the useful abstractions, forcing agents to
navigate the relational structure through those APIs.
---------------------------------------------------------------------
"""

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Iterable, Tuple

# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def build_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def execute_script(conn: sqlite3.Connection, script: str):
    conn.executescript(script)
    conn.commit()


# ------------------------------------------------------------------
# Schema (augmented)
# ------------------------------------------------------------------

_SCHEMA = """
-- Company master table (only NIKE is required, but we add decoys)
CREATE TABLE companies (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL
);

-- Commitment type master (e.g. operating leases, capital leases ...)
CREATE TABLE commitment_types (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL,
    description TEXT NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
);

-- Normalised schedule amounts for each commitment type and fiscal year
CREATE TABLE commitment_schedules (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    commitment_type_id  INTEGER NOT NULL,
    fiscal_year         INTEGER NOT NULL,         -- 4-digit or 9999 for "thereafter"
    amount_millions     REAL    NOT NULL,
    FOREIGN KEY(commitment_type_id) REFERENCES commitment_types(id) ON DELETE CASCADE
);

-- Some distracting, non-essential tables (agents/tools won’t need them)
CREATE TABLE rating_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL,
    agency      TEXT NOT NULL,
    rating      TEXT NOT NULL,
    as_of_date  TEXT NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE covenant_limits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL,
    covenant    TEXT NOT NULL,
    limit_value TEXT NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
);
"""


# ------------------------------------------------------------------
# Data population helpers
# ------------------------------------------------------------------

def insert_companies(conn: sqlite3.Connection) -> dict[str, int]:
    """Insert several companies and return mapping name -> id."""
    companies = [
        "NIKE, Inc.",  # our target company
        "Adidas AG",
        "Puma SE",
        "Under Armour, Inc.",
        "ASICS Corporation",
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO companies(name) VALUES (?);", [(c,) for c in companies])
    conn.commit()
    return {name: idx for idx, name in cur.execute("SELECT id, name FROM companies;").fetchall()}


def insert_commitment_types(conn: sqlite3.Connection, company_map: dict[str, int]) -> dict[Tuple[str, str], int]:
    """Insert several commitment types for each company.

    Returns a mapping of (company_name, description) -> commitment_type_id
    """
    commitment_catalogue = [
        "operating leases",
        "capital leases",
        "long-term debt",
        "endorsement contracts",
        "product purchase obligations",
        "other",
    ]
    rows: list[Tuple[int, str]] = []
    for comp in company_map.values():
        for desc in commitment_catalogue:
            rows.append((comp, desc))
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO commitment_types(company_id, description) VALUES (?, ?);",
        rows,
    )
    conn.commit()

    # Build and return mapping
    cur = conn.execute(
        "SELECT ct.id, c.name, ct.description\n           FROM commitment_types ct\n           JOIN companies c ON c.id = ct.company_id;"
    )
    return {(name, desc): cid for cid, name, desc in cur.fetchall()}


def random_amount() -> float:
    """Pseudo-realistic random amount (in millions)."""
    return round(random.uniform(1, 4000), 2)


def insert_commitment_schedules(
    conn: sqlite3.Connection,
    ct_map: dict[Tuple[str, str], int],
):
    """Populate schedules with both signal and noise data."""
    rows = []

    fiscal_years = [2015, 2016, 2017, 2018, 2019, 9999]

    # 1. The *true* data for NIKE – capital leases (signal)
    nike_capital_schedule = {
        2015: 36,
        2016: 35,
        2017: 1,
        2018: 1,
        2019: 1,
        9999: 0,  # thereafter bucket
    }
    nike_capital_id = ct_map[("NIKE, Inc.", "capital leases")]
    for fy, amt in nike_capital_schedule.items():
        rows.append((nike_capital_id, fy, amt))

    # 2. NIKE’s other commitment types – random numbers (distraction)
    for desc in [d for d in ct_map.keys() if d[0] == "NIKE, Inc." and d[1] != "capital leases"]:
        ctid = ct_map[desc]
        for fy in fiscal_years:
            rows.append((ctid, fy, random_amount()))

    # 3. All commitment types for *other* companies – random numbers (more distraction)
    for (comp, desc), ctid in ct_map.items():
        if comp == "NIKE, Inc.":
            continue  # already handled
        for fy in fiscal_years:
            rows.append((ctid, fy, random_amount()))

    # Bulk insert
    conn.executemany(
        "INSERT INTO commitment_schedules(commitment_type_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# -----------------------------
# Main entry point
# -----------------------------

def generate_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure deterministic rebuild
    with build_connection(db_path) as conn:
        execute_script(conn, _SCHEMA)
        company_map = insert_companies(conn)
        ct_map = insert_commitment_types(conn, company_map)
        insert_commitment_schedules(conn, ct_map)
        # Optionally populate the non-essential tables with noise
        populate_misc_noise(conn, company_map)


def populate_misc_noise(conn: sqlite3.Connection, company_map: dict[str, int]):
    agencies = ["S&P", "Moody's", "Fitch"]
    ratings = ["AAA", "AA+", "AA", "AA-", "A+", "A"]
    covenants = [
        ("fixed-asset disposal limit", "< 15% of net PP&E"),
        ("secured-debt cap", "<= 30% of total debt"),
        ("min capitalisation ratio", "> 60%"),
    ]
    cur = conn.cursor()
    # rating_history
    for comp_name, comp_id in company_map.items():
        for agency in agencies:
            cur.execute(
                "INSERT INTO rating_history(company_id, agency, rating, as_of_date) VALUES (?, ?, ?, ?);",
                (comp_id, agency, random.choice(ratings), "2014-12-31"),
            )
    # covenant_limits
    for comp_name, comp_id in company_map.items():
        for cov, lim in covenants:
            cur.execute(
                "INSERT INTO covenant_limits(company_id, covenant, limit_value) VALUES (?, ?, ?);",
                (comp_id, cov, lim),
            )
    conn.commit()


# -----------------------------
# CLI wrapper
# -----------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    generate_database(db_path)
    print(f"Augmented synthetic database created at {db_path}")