import argparse
import os
import sqlite3
from random import randint, uniform
from typing import List, Tuple, Dict

"""
Augmented Synthetic DB Generator
--------------------------------
This script builds a **larger and more realistic** SQLite database than the one
in the minimal environment.  The schema is intentionally split across multiple
entities so that a reasoning agent must take several hops to reach the final
answer.

Schema (high-level)
===================
1. companies
   • id (PK)
   • name

2. reporting_periods
   • id (PK)
   • year                -- calendar year (2003 … 2009)
   • period_label        -- textual description (e.g. "December 31")

3. translation_adjustment_balances
   • id (PK)
   • company_id  (FK → companies.id)
   • period_id   (FK → reporting_periods.id)
   • balance_millions     -- amount in millions USD

4. revenues  (DISTRACTOR TABLE)
   • id (PK)
   • company_id
   • period_id
   • revenue_millions

Only (3) is required for the correct answer, but the other tables—and extra
rows—add noise so that tool selection and query planning become harder for an
LLM-based agent.
"""

# ---------------------------------------------------------------------------
# Helpers to build each part of the database
# ---------------------------------------------------------------------------

def _create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_periods (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            period_label TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS translation_adjustment_balances (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id       INTEGER NOT NULL,
            period_id        INTEGER NOT NULL,
            balance_millions REAL    NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (period_id)  REFERENCES reporting_periods(id)
        );
        """
    )

    # A completely unrelated table to make the DB larger
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenues (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id       INTEGER NOT NULL,
            period_id        INTEGER NOT NULL,
            revenue_millions REAL    NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (period_id)  REFERENCES reporting_periods(id)
        );
        """
    )
    conn.commit()


def _insert_companies(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert a small universe of companies and return a mapping name → id."""
    companies = ["Devon 2019", "AlphaCorp", "BetaInc"]
    cur = conn.cursor()
    for name in companies:
        cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    conn.commit()
    # Build the mapping
    rows = cur.execute("SELECT id, name FROM companies;").fetchall()
    return {name: cid for cid, name in rows}


def _insert_periods(conn: sqlite3.Connection) -> Dict[int, int]:
    """Insert periods 2003-2009 (December 31) and return mapping year → id."""
    years = range(2003, 2010)
    cur = conn.cursor()
    for yr in years:
        cur.execute(
            "INSERT OR IGNORE INTO reporting_periods(year, period_label) VALUES (?, ?);",
            (yr, "December 31"),
        )
    conn.commit()
    rows = cur.execute("SELECT id, year FROM reporting_periods;").fetchall()
    return {year: pid for pid, year in rows}


def _insert_translation_adjustments(
    conn: sqlite3.Connection,
    company_map: Dict[str, int],
    period_map: Dict[int, int],
) -> None:
    """Populate translation-adjustment balances for multiple companies."""

    devon_balances: Dict[int, float] = {
        2004: 1054.0,
        2005: 1216.0,
        2006: 1219.0,
        2007: 2566.0,
    }

    # Insert Devon 2019 rows
    cur = conn.cursor()
    for yr, bal in devon_balances.items():
        cur.execute(
            """
            INSERT OR REPLACE INTO translation_adjustment_balances
                (company_id, period_id, balance_millions)
            VALUES (?, ?, ?);
            """,
            (company_map["Devon 2019"], period_map[yr], bal),
        )

    # Insert random / distractor data for two other companies across all years
    for other_co in ("AlphaCorp", "BetaInc"):
        for yr in period_map.keys():
            fake_balance = round(uniform(500.0, 3000.0), 1)
            cur.execute(
                "INSERT OR REPLACE INTO translation_adjustment_balances (company_id, period_id, balance_millions) VALUES (?, ?, ?);",
                (company_map[other_co], period_map[yr], fake_balance),
            )
    conn.commit()


def _insert_revenues(conn: sqlite3.Connection, company_map: Dict[str, int], period_map: Dict[int, int]):
    """Populate a completely unrelated revenue table (noise)."""
    cur = conn.cursor()
    for cid in company_map.values():
        for yr in period_map.keys():
            rev = round(uniform(1000.0, 10000.0), 1)
            cur.execute(
                "INSERT OR REPLACE INTO revenues(company_id, period_id, revenue_millions) VALUES (?, ?, ?);",
                (cid, period_map[yr], rev),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Public entry-point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str) -> None:
    """Create the augmented DB and populate it with data."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        _create_tables(conn)
        company_map = _insert_companies(conn)
        period_map = _insert_periods(conn)
        _insert_translation_adjustments(conn, company_map, period_map)
        _insert_revenues(conn, company_map, period_map)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to create the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()