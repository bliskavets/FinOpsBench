import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** generator produces a *richer* SQLite database than the
initial version.  It introduces additional tables and a lot more data records
that are **not** required to answer the target question, with the explicit goal
of making the reasoning space larger (and therefore harder) for an autonomous
agent.

Schema overview
===============
1. companies
   * id INTEGER PRIMARY KEY
   * name TEXT NOT NULL UNIQUE

2. financial_metrics
   * id INTEGER PRIMARY KEY
   * company_id INTEGER NOT NULL REFERENCES companies(id)
   * fiscal_year INTEGER NOT NULL
   * metric TEXT NOT NULL  -- e.g. "net_revenue", "net_income", "ebitda" …
   * value_million REAL NOT NULL  -- value **in millions of USD**

   A composite index on (company_id, fiscal_year, metric) ensures fast lookup.

Rationale
---------
*  The **same** two numeric facts that are necessary for the solution are still
   present, but they are now *embedded* in a bigger pool of unrelated facts
   (different companies, different metrics, extra years).  An agent must know
   **which company (“Entergy Louisiana – Consolidated”)** and **which metric**
   to select.
*  The previously direct *delta* table is **removed**.  Agents now need to
   fetch two independent *net-income* figures (2015 & 2014) and compute the
   delta themselves (or call an appropriate tool built on top of this DB).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # companies
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # ------------------------------------------------------------------
    # financial_metrics
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id           INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            metric       TEXT NOT NULL,
            value_million REAL NOT NULL,

            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # Helpful composite index for fast look-ups
    cur.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_metrics_key ON financial_metrics(company_id, fiscal_year, metric);"
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Helper functions to insert rows
# ---------------------------------------------------------------------------

def add_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    (cid,) = cur.fetchone()
    return cid


def add_metric_rows(cur: sqlite3.Cursor, rows: List[Tuple[int, int, str, float]]):
    """Bulk-insert rows into *financial_metrics* table."""
    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_metrics(company_id, fiscal_year, metric, value_million)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )


# ---------------------------------------------------------------------------
# Populate database with both *useful* and *distracting* data
# ---------------------------------------------------------------------------

def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Important company: the consolidated entity that matters for the task
    entergy_cons_id = add_company(cur, "Entergy Louisiana – Consolidated")

    # A couple of distracting subsidiaries
    sub_a_id = add_company(cur, "Entergy Subsidiary A")
    sub_b_id = add_company(cur, "Entergy Subsidiary B")

    # ------------------------------------------------------------------
    # Insert *net_revenue* (useful & decoys)
    # ------------------------------------------------------------------
    revenue_rows = [
        # True, task-critical value
        (entergy_cons_id, 2016, "net_revenue", 2438.4),

        # Older consolidated data (not needed)
        (entergy_cons_id, 2015, "net_revenue", 2408.8),
        (entergy_cons_id, 2014, "net_revenue", 2390.1),

        # Subsidiary decoys for 2016
        (sub_a_id, 2016, "net_revenue", 1210.0),
        (sub_b_id, 2016, "net_revenue",  845.0),
    ]

    # ------------------------------------------------------------------
    # Insert *net_income* for consolidated + decoys
    # ------------------------------------------------------------------
    income_rows = [
        # Needed numbers
        (entergy_cons_id, 2015, "net_income", 500.6),
        (entergy_cons_id, 2014, "net_income", 500.0),

        # Add more years to mislead
        (entergy_cons_id, 2016, "net_income", 676.0),
        (entergy_cons_id, 2013, "net_income", 498.2),

        # Subsidiary net_income variants
        (sub_a_id, 2015, "net_income", 220.0),
        (sub_a_id, 2014, "net_income", 215.0),
        (sub_b_id, 2015, "net_income", 180.0),
        (sub_b_id, 2014, "net_income", 178.0),
    ]

    # ------------------------------------------------------------------
    # Some *completely unrelated* metrics just for noise
    # ------------------------------------------------------------------
    noise_rows = [
        (entergy_cons_id, 2016, "ebitda", 1100.0),
        (sub_a_id, 2016, "operating_expenses", 900.0),
        (sub_b_id, 2016, "cash_flow", 300.0),
    ]

    add_metric_rows(cur, revenue_rows + income_rows + noise_rows)

    conn.commit()


# ---------------------------------------------------------------------------
# Builder entry-point
# ---------------------------------------------------------------------------

def build_database(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
