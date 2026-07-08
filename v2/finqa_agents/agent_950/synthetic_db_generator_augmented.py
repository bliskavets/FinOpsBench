"""synthetic_db_generator_augmented.py

Augmented synthetic database generator for the Humana Inc. restricted stock
activity case study.  Compared with the minimal generator, this version:

1. Splits the information across multiple related tables (companies, periods,
   activity types, stock activity, and fair-value details) instead of a single
   flat table.
2. Introduces additional, irrelevant companies and periods to increase the
   search space and create potential distractors for an agent.
3. Keeps the critical data for Humana Inc. – period 2007 – so the true answer
   can still be derived via the correct tool chain.

The resulting SQLite database is stored at the path supplied via --output
(default: "synthetic_finance.db").
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper functions -----------------------------------------------------------
# ---------------------------------------------------------------------------


def _exec(cur: sqlite3.Cursor, sql: str, params: Tuple = ()) -> None:
    """Execute a single SQL statement."""
    cur.execute(sql, params)


# ---------------------------------------------------------------------------
# Core generator -------------------------------------------------------------
# ---------------------------------------------------------------------------


def generate_db(db_path: Path) -> None:
    """Build the augmented finance database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definitions ------------------------------------------------
    # ------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE activity_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE stock_activity (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL,
            activity_type_id INTEGER NOT NULL,
            shares          INTEGER NOT NULL,
            FOREIGN KEY (period_id)        REFERENCES periods(id),
            FOREIGN KEY (activity_type_id) REFERENCES activity_types(id)
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE activity_fair_values (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_activity_id INTEGER NOT NULL,
            fair_value       REAL    NOT NULL,
            FOREIGN KEY (stock_activity_id) REFERENCES stock_activity(id)
        );
        """,
    )

    # ------------------------------------------------------------------
    # Reference data ----------------------------------------------------
    # ------------------------------------------------------------------
    companies = [
        ("Humana Inc."),  # id = 1 (deterministic)
        ("Foo Corp."),    # irrelevant noise company
        ("ExampleCo")     # another distractor
    ]
    cur.executemany("INSERT INTO companies(name) VALUES (?);", [(c,) for c in companies])

    # Activity types (fixed order => deterministic IDs)
    activity_types = [
        "nonvested_begin",  # id=1
        "granted",          # id=2
        "vested",           # id=3
        "forfeited",        # id=4
        "nonvested_end",    # id=5
    ]
    cur.executemany("INSERT INTO activity_types(name) VALUES (?);", [(a,) for a in activity_types])

    # ------------------------------------------------------------------
    # Populate periods --------------------------------------------------
    # ------------------------------------------------------------------
    period_rows: List[Tuple[int, int]] = []  # (company_id, fiscal_year)
    for company_id in range(1, 4):  # 3 companies
        for year in (2005, 2006, 2007):
            period_rows.append((company_id, year))
    cur.executemany(
        "INSERT INTO periods(company_id, fiscal_year) VALUES (?, ?);", period_rows
    )

    # Helper to fetch a period ID quickly
    def period_id(c_id: int, year: int) -> int:
        row = cur.execute(
            "SELECT id FROM periods WHERE company_id=? AND fiscal_year=?;", (c_id, year)
        ).fetchone()
        return row[0]

    # Helper to get activity_type_id by name
    def atype_id(name: str) -> int:
        row = cur.execute(
            "SELECT id FROM activity_types WHERE name=?;", (name,)
        ).fetchone()
        return row[0]

    # ------------------------------------------------------------------
    # Insert true data for Humana Inc. (company_id = 1) -----------------
    # ------------------------------------------------------------------
    humana_2007_pid = period_id(1, 2007)
    humana_data_2007 = {
        "nonvested_begin": (1_107_455, 45.86),
        "granted": (852_353, 63.59),
        "vested": (51_206, 56.93),  # absolute value only
        "forfeited": (63_624, 49.65),
        "nonvested_end": (1_844_978, 53.61),
    }
    for act_name, (shares, fv) in humana_data_2007.items():
        a_id = atype_id(act_name)
        cur.execute(
            "INSERT INTO stock_activity(period_id, activity_type_id, shares) VALUES (?,?,?);",
            (humana_2007_pid, a_id, shares),
        )
        sa_id = cur.lastrowid
        cur.execute(
            "INSERT INTO activity_fair_values(stock_activity_id, fair_value) VALUES (?,?);",
            (sa_id, fv),
        )

    # ------------------------------------------------------------------
    # Generate noise data for other companies / periods -----------------
    # ------------------------------------------------------------------
    def _random_shares() -> int:
        return randint(10_000, 2_000_000)

    def _random_fv() -> float:
        return round(uniform(10, 120), 2)

    for c_id in (2, 3):  # noise companies
        for yr in (2005, 2006, 2007):
            pid = period_id(c_id, yr)
            for act in activity_types:
                shares = _random_shares()
                fv = _random_fv()
                cur.execute(
                    "INSERT INTO stock_activity(period_id, activity_type_id, shares) VALUES (?,?,?);",
                    (pid, atype_id(act), shares),
                )
                sa_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO activity_fair_values(stock_activity_id, fair_value) VALUES (?,?);",
                    (sa_id, fv),
                )

    # Also add noise for Humana other years (2005, 2006)
    for yr in (2005, 2006):
        pid = period_id(1, yr)
        for act in activity_types:
            shares = _random_shares()
            fv = _random_fv()
            cur.execute(
                "INSERT INTO stock_activity(period_id, activity_type_id, shares) VALUES (?,?,?);",
                (pid, atype_id(act), shares),
            )
            sa_id = cur.lastrowid
            cur.execute(
                "INSERT INTO activity_fair_values(stock_activity_id, fair_value) VALUES (?,?);",
                (sa_id, fv),
            )

    # Commit & close ----------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point ---------------------------------------------------------------
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # ensure deterministic content

    generate_db(db_path)
    print(f"Augmented synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
