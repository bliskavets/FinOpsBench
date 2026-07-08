import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a noticeably more complex SQLite database for the Entergy securitisation
bond scenario.  The schema introduces additional companies, multiple bond
issues per company and, for each bond issue, any number of individual tranches.
Unrelated data are peppered throughout to distract naïve agents.

Nevertheless, *all* information needed to answer the target question is still
present and internally-consistent.  Specifically, the portion of Entergy Gulf
States Reconstruction Funding I, LLC’s ‘Senior Secured Transition Bonds Series
A’ that matures in 2022 remains 34.7 %.
"""

DB_DEFAULT_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Core data that must remain consistent with the narrative in the prompt.
# ---------------------------------------------------------------------------

ENTERGY_COMPANY_NAME = "Entergy Gulf States Reconstruction Funding I, LLC"
ENTERGY_SERIES_A = "Senior Secured Transition Bonds Series A"

ENTERY_SERIES_A_TRANCHES = [
    # tranche_name, interest_rate (%), due_year, amount_thousand USD
    ("tranche a-1", 5.51, 2013, 93_500),
    ("tranche a-2", 5.79, 2018, 121_600),
    ("tranche a-3", 5.93, 2022, 114_400),
]

SERIES_A_TOTAL = 329_500  # thousands USD  ⇨  329,500,000 USD face value

# ---------------------------------------------------------------------------
# Extra (distracting) synthetic data.
# ---------------------------------------------------------------------------
EXTRA_COMPANIES = [
    "Atlantic Utility Finance Corp.",
    "Midwest Energy Trust", 
    "Sunset Renewables Funding SPV", 
]

# Each extra company will receive between one and three fictitious bond issues
# with randomised totals / tranches so that agents cannot simply sum every
# record that matches e.g. a due_year.

def _random_bond_issues(company_id: int, rng: random.Random):
    num_issues = rng.randint(1, 3)
    issues = []
    tranches = []
    for _ in range(num_issues):
        series_name = f"Funding Bonds Series {rng.choice('BCDEFGH')}"
        issue_id = None  # placeholder, filled after insert
        total_amount = rng.randint(150_000, 500_000)
        issues.append((company_id, series_name, _random_date(rng), total_amount))

        # Build 2-4 tranches whose amounts sum exactly to total_amount.
        remaining = total_amount
        tranche_idx = 1
        while remaining:
            if remaining < 40_000:
                amt = remaining
            else:
                amt = rng.randint(30_000, min(120_000, remaining))
            if tranche_idx == 4:  # make final tranche swallow remainder
                amt = remaining
            tranches.append((series_name, tranche_idx, rng.uniform(3.0, 7.0), rng.choice([2023, 2024, 2025, 2027, 2030]), amt))
            remaining -= amt
            tranche_idx += 1
    return issues, tranches

def _random_date(rng: random.Random) -> str:
    """Return a random ISO date between 2005-01-01 and 2020-12-31."""
    start = date(2005, 1, 1)
    delta = rng.randint(0, (date(2020, 12, 31) - start).days)
    d = start + timedelta(days=delta)
    return d.isoformat()

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bond_issues (
            issue_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL REFERENCES companies(company_id),
            series_name  TEXT NOT NULL,
            issued_date  TEXT NOT NULL,                -- ISO-8601 date
            total_amount_thousand INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tranches (
            tranche_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id     INTEGER NOT NULL REFERENCES bond_issues(issue_id),
            tranche_name TEXT NOT NULL,
            interest_rate REAL NOT NULL,
            due_year     INTEGER NOT NULL,
            amount_thousand INTEGER NOT NULL
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def _populate_core_data(conn: sqlite3.Connection):
    """Insert the canonical Entergy data required to answer the question."""
    cur = conn.cursor()

    # 1) Company
    cur.execute("INSERT INTO companies (name) VALUES (?)", (ENTERGY_COMPANY_NAME,))
    entergy_id = cur.lastrowid

    # 2) Bond Issue (Series A)
    cur.execute(
        """
        INSERT INTO bond_issues (company_id, series_name, issued_date, total_amount_thousand)
        VALUES (?, ?, '2007-06-01', ?)
        """,
        (entergy_id, ENTERGY_SERIES_A, SERIES_A_TOTAL),
    )
    series_a_issue_id = cur.lastrowid

    # 3) Tranches
    cur.executemany(
        """
        INSERT INTO tranches (issue_id, tranche_name, interest_rate, due_year, amount_thousand)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (series_a_issue_id, t_name, rate, due, amt)
            for (t_name, rate, due, amt) in ENTERY_SERIES_A_TRANCHES
        ],
    )

    conn.commit()


def _populate_extra_data(conn: sqlite3.Connection, rng: random.Random):
    cur = conn.cursor()

    for comp_name in EXTRA_COMPANIES:
        cur.execute("INSERT INTO companies (name) VALUES (?)", (comp_name,))
        company_id = cur.lastrowid

        issues, tranches_proto = _random_bond_issues(company_id, rng)
        # Insert issues first so we have real issue_ids
        issue_id_map = {}
        for (cid, series_name, issued_date, total_amt) in issues:
            cur.execute(
                """INSERT INTO bond_issues (company_id, series_name, issued_date, total_amount_thousand)
                VALUES (?, ?, ?, ?)""",
                (cid, series_name, issued_date, total_amt),
            )
            issue_id_map[series_name] = cur.lastrowid

        # Insert corresponding tranches
        tranche_rows = []
        for (series_name, idx, rate, due, amt) in tranches_proto:
            issue_id = issue_id_map[series_name]
            tranche_rows.append((issue_id, f"tranche {idx}", rate, due, amt))
        cur.executemany(
            """
            INSERT INTO tranches (issue_id, tranche_name, interest_rate, due_year, amount_thousand)
            VALUES (?, ?, ?, ?, ?)
            """,
            tranche_rows,
        )
    conn.commit()

# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def build_database(db_path: Path = DB_DEFAULT_PATH, seed: int = 42):
    rng = random.Random(seed)
    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        _populate_core_data(conn)
        _populate_extra_data(conn, rng)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument("--output", default=str(DB_DEFAULT_PATH), help="Path to output SQLite DB file")
    args = parser.parse_args()
    build_database(Path(args.output))
