#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database that models several aspects of the company’s
financing structure.  The schema is intentionally more elaborate than strictly
necessary for the target question so that automated agents have to navigate a
larger search space.

The correct answer (39.1 %) can still be deduced from the data but now requires
(i) filtering the right *venture_type* ("unconsolidated"), (ii) picking the
proper *debt_category* ("aggregate") and (iii) combining information that is
stored in **two different tables**.

Tables
------
1. debt_summary
   • One row per (date, venture_type, debt_category, currency)
   • Stores the *total* debt figure for the given slice (in billions of the
     stated currency).

2. company_debt_share
   • One row per (date, venture_type, debt_category, currency)
   • Stores the *company’s* share of that debt (in billions of the same
     currency).

3. venture_debt_detail   ← noise table (not needed to answer the Q-uestion)
   • Contains per-venture, per-date debt amounts.  Populated with a variety of
     additional data to increase the size of the DB and offer plausible
     distractions to an LLM agent.

The generator accepts a single optional argument –-output – that specifies the
file path where the SQLite DB is written (defaults to ``synthetic_finance.db``).
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Parameters that control the amount of *noise* data                         #
###############################################################################
NUM_RANDOM_VENTURES = 25  # number of fake ventures inserted into detail table
RANDOM_YEARS = [2013, 2014, 2015, 2016]  # years for which detail rows are made
VENTURE_TYPES = ["consolidated", "unconsolidated", "equity-method"]
CURRENCIES = ["USD", "CAD", "EUR"]

###############################################################################
# Schema creation                                                            #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,
            venture_type TEXT NOT NULL,
            debt_category TEXT NOT NULL,
            amount_billion REAL NOT NULL,
            currency TEXT NOT NULL,
            UNIQUE (as_of_date, venture_type, debt_category, currency)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_debt_share (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,
            venture_type TEXT NOT NULL,
            debt_category TEXT NOT NULL,
            amount_billion REAL NOT NULL,
            currency TEXT NOT NULL,
            UNIQUE (as_of_date, venture_type, debt_category, currency)
        );
        """
    )

    # Extra table with fine-grained per-venture figures to enlarge the search
    # space (this data is *irrelevant* for the answer).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS venture_debt_detail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venture_code TEXT NOT NULL,
            as_of_date TEXT NOT NULL,
            venture_type TEXT NOT NULL,
            debt_category TEXT NOT NULL,
            amount_million REAL NOT NULL,
            currency TEXT NOT NULL
        );
        """
    )
    conn.commit()

###############################################################################
# Data population                                                            #
###############################################################################

ANSWER_DATE = "2014-12-31"


def insert_core_figures(cur: sqlite3.Cursor) -> None:
    """Insert the *true* numbers that are required to derive the final answer."""
    # Total aggregate debt of *unconsolidated* JVs at 2014-12-31
    cur.execute(
        """INSERT OR IGNORE INTO debt_summary
            (as_of_date, venture_type, debt_category, amount_billion, currency)
           VALUES (?,           ?,            ?,            ?,              ?)
        """,
        (ANSWER_DATE, "unconsolidated", "aggregate", 4.6, "USD"),
    )

    # Company’s share of that debt
    cur.execute(
        """INSERT OR IGNORE INTO company_debt_share
            (as_of_date, venture_type, debt_category, amount_billion, currency)
           VALUES (?,           ?,            ?,            ?,              ?)
        """,
        (ANSWER_DATE, "unconsolidated", "aggregate", 1.8, "USD"),
    )


def insert_distractor_figures(cur: sqlite3.Cursor) -> None:
    """Insert additional rows that are *not* needed for the answer but make the
    environment noisier.  These include other venture types, other dates,
    different currencies, etc.
    """
    # Some other totals & shares for different venture_types / dates
    distractor_rows: List[Tuple[str, str, str, float, str]] = [
        ("2014-12-31", "consolidated", "aggregate", 10.2, "USD"),
        ("2014-12-31", "equity-method", "aggregate", 3.3, "USD"),
        ("2013-12-31", "unconsolidated", "aggregate", 4.1, "USD"),
        ("2015-12-31", "unconsolidated", "aggregate", 4.9, "USD"),
        ("2014-12-31", "unconsolidated", "non-recourse", 3.7, "USD"),
        # some CAD figures just to add currency variety
        ("2014-12-31", "unconsolidated", "aggregate", 6.0, "CAD"),
    ]

    for row in distractor_rows:
        cur.execute(
            """INSERT OR IGNORE INTO debt_summary
                (as_of_date, venture_type, debt_category, amount_billion, currency)
               VALUES (?, ?, ?, ?, ?)""",
            row,
        )

    # Company shares for distractors
    distractor_share_rows: List[Tuple[str, str, str, float, str]] = [
        ("2014-12-31", "consolidated", "aggregate", 10.2 * 0.60, "USD"),
        ("2013-12-31", "unconsolidated", "aggregate", 4.1 * 0.38, "USD"),
        ("2015-12-31", "unconsolidated", "aggregate", 4.9 * 0.40, "USD"),
        ("2014-12-31", "unconsolidated", "non-recourse", 3.7 * 0.42, "USD"),
        ("2014-12-31", "unconsolidated", "aggregate", 6.0 * 0.39, "CAD"),
    ]
    for row in distractor_share_rows:
        cur.execute(
            """INSERT OR IGNORE INTO company_debt_share
                (as_of_date, venture_type, debt_category, amount_billion, currency)
               VALUES (?, ?, ?, ?, ?)""",
            row,
        )


# ---------------------------------------------------------------------------
# Helper for generating large quantity of irrelevant detail data
# ---------------------------------------------------------------------------

def _random_date_in_year(year: int) -> str:
    start = date(year, 1, 1)
    # Uniformly sample a day within the year
    delta = timedelta(days=random.randint(0, 364))
    return (start + delta).isoformat()


def insert_random_venture_details(cur: sqlite3.Cursor) -> None:
    ventures = [f"JV_{i:03d}" for i in range(1, NUM_RANDOM_VENTURES + 1)]
    for venture_code in ventures:
        venture_type = random.choice(VENTURE_TYPES)
        currency = random.choice(CURRENCIES)
        for yr in RANDOM_YEARS:
            # Each venture gets between 2 and 5 snapshots per year
            for _ in range(random.randint(2, 5)):
                as_of_date = _random_date_in_year(yr)
                debt_category = random.choice(["aggregate", "non-recourse", "recourse"])
                # debt in millions, between 10 and 900
                amount_mn = round(random.uniform(10.0, 900.0), 1)
                cur.execute(
                    """INSERT INTO venture_debt_detail
                        (venture_code, as_of_date, venture_type, debt_category, amount_million, currency)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (venture_code, as_of_date, venture_type, debt_category, amount_mn, currency),
                )

###############################################################################
# Main entry point                                                           #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    out_path = Path(args.output).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(out_path) as conn:
        create_schema(conn)
        cur = conn.cursor()
        insert_core_figures(cur)
        insert_distractor_figures(cur)
        insert_random_venture_details(cur)
        conn.commit()

    print(f"Augmented synthetic DB written to '{out_path}' (total changes = {conn.total_changes}).")


if __name__ == "__main__":
    main()
