"""synthetic_db_generator_augmented.py

Augmented synthetic database generator for the Republic-Services EPS task.
--------------------------------------------------------------------------
Compared with the minimalist version, this generator creates a *richer* set
of inter-related tables in order to make the retrieval path longer and more
confusing for autonomous agents.  The key design choices are:

1.   Data are normalised across **companies**, **reporting periods** and
     **financial metrics** – the value we care about lives three joins away.
2.   Unrelated companies (noise) and extra metrics are inserted so that
     naïve enumeration will surface many irrelevant rows.
3.   The naming of tables/columns mimics a small-scale XBRL-style schema to
     add realism.

Despite the added complexity, the information required to answer the
question (income from continuing operations available to common
stockholders and basic earnings per share for Republic Services, FY-2008)
remains present and *unique* in the data.
"""

import argparse
import os
import random
import sqlite3
from datetime import date
from typing import List, Tuple

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def fresh_connection(db_path: str) -> sqlite3.Connection:
    """(Over)write an SQLite file and return a connection."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    # Foreign-key constraints help catch programming errors while we build
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE companies (
            id         INTEGER PRIMARY KEY,
            ticker     TEXT UNIQUE NOT NULL,
            name       TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reporting_periods (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL REFERENCES companies(id),
            period_name   TEXT NOT NULL,          -- e.g. FY2008, Q2-09
            fiscal_year   INTEGER NOT NULL,
            start_date    TEXT NOT NULL,          -- ISO YYYY-MM-DD
            end_date      TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY,
            code        TEXT UNIQUE NOT NULL,  -- e.g. basic_eps
            description TEXT NOT NULL,
            units       TEXT NOT NULL          -- e.g. USD/share, MM USD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facts (
            id           INTEGER PRIMARY KEY,
            period_id    INTEGER NOT NULL REFERENCES reporting_periods(id),
            metric_id    INTEGER NOT NULL REFERENCES metrics(id),
            value        REAL NOT NULL
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding utilities
# ---------------------------------------------------------------------------

def insert_companies(cur: sqlite3.Cursor) -> None:
    companies = [
        (1, "RSG", "Republic Services, Inc."),
        (2, "ACME", "Acme Industrial"),
        (3, "GBX", "Globex Corporation"),
    ]
    cur.executemany("INSERT INTO companies (id, ticker, name) VALUES (?, ?, ?);", companies)


def insert_metrics(cur: sqlite3.Cursor) -> None:
    metrics = [
        (1, "revenue", "Total revenue", "MM USD"),
        (
            2,
            "income_from_continuing_operations_available_to_common_stockholders",
            "Income from continuing operations available to common stockholders",
            "MM USD",
        ),
        (3, "basic_earnings_per_share", "Basic earnings per share", "USD/share"),
        (4, "diluted_earnings_per_share", "Diluted earnings per share", "USD/share"),
        # some noise metrics
        (5, "total_assets", "Total assets", "MM USD"),
        (6, "operating_cash_flow", "Operating cash flow", "MM USD"),
    ]
    cur.executemany(
        "INSERT INTO metrics (id, code, description, units) VALUES (?, ?, ?, ?);",
        metrics,
    )


def make_period(cur: sqlite3.Cursor, company_id: int, fiscal_year: int) -> int:
    """Insert a full-year period row and return its row-id."""
    period_name = f"FY{fiscal_year}"
    start_date = date(fiscal_year, 1, 1).isoformat()
    end_date = date(fiscal_year, 12, 31).isoformat()
    cur.execute(
        """
        INSERT INTO reporting_periods (company_id, period_name, fiscal_year, start_date, end_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        (company_id, period_name, fiscal_year, start_date, end_date),
    )
    return cur.lastrowid


def seed_noise_facts(cur: sqlite3.Cursor, period_id: int, metric_ids: List[int]) -> None:
    """Insert random numbers for the supplied metrics (used for other companies)."""
    rows: List[Tuple[int, int, float]] = []
    for mid in metric_ids:
        val = round(random.uniform(50.0, 10000.0), 2)
        rows.append((period_id, mid, val))
    cur.executemany("INSERT INTO facts (period_id, metric_id, value) VALUES (?, ?, ?);", rows)


def insert_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    insert_companies(cur)
    insert_metrics(cur)

    # Metric id look-ups (avoid hard-coding magic numbers later)
    cur.execute(
        "SELECT id, code FROM metrics WHERE code IN (?,?,?,?);",
        (
            "revenue",
            "income_from_continuing_operations_available_to_common_stockholders",
            "basic_earnings_per_share",
            "diluted_earnings_per_share",
        ),
    )
    metric_map = {code: mid for (mid, code) in cur.fetchall()}

    # ── Republic Services ────────────────────────────────────────────────────
    period_2008 = make_period(cur, company_id=1, fiscal_year=2008)
    period_2007 = make_period(cur, company_id=1, fiscal_year=2007)

    facts_republic = [
        # FY-2008
        (period_2008, metric_map["revenue"], 9362.2),
        (
            period_2008,
            metric_map["income_from_continuing_operations_available_to_common_stockholders"],
            285.7,
        ),
        (period_2008, metric_map["basic_earnings_per_share"], 0.76),
        (period_2008, metric_map["diluted_earnings_per_share"], 0.75),
        # FY-2007
        (period_2007, metric_map["revenue"], 9244.9),
        (
            period_2007,
            metric_map["income_from_continuing_operations_available_to_common_stockholders"],
            423.2,
        ),
        (period_2007, metric_map["basic_earnings_per_share"], 1.10),
        (period_2007, metric_map["diluted_earnings_per_share"], 1.09),
    ]
    cur.executemany(
        "INSERT INTO facts (period_id, metric_id, value) VALUES (?, ?, ?);", facts_republic
    )

    # ── Noise: other companies & random metrics ─────────────────────────────
    all_metric_ids = [row[0] for row in cur.execute("SELECT id FROM metrics;")]
    for comp_id in (2, 3):
        for yr in (2007, 2008):
            p_id = make_period(cur, company_id=comp_id, fiscal_year=yr)
            seed_noise_facts(cur, p_id, all_metric_ids)

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Destination path of the generated SQLite DB.",
    )
    args = parser.parse_args()

    conn = fresh_connection(args.output)
    try:
        create_schema(conn)
        insert_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
