#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

An "augmented" version of the original database builder that makes the data
model intentionally more elaborate (and therefore harder for an agent to
navigate).

Key design choices for additional complexity
--------------------------------------------
1. Two-table normalisation – year information is stored in a dedicated table
   (`calendar_year`) and the actual sensitivity numbers live in a separate
   table (`credit_spread_sensitivity_snapshot`).  Agents have to join the two
   to get from the calendar year to the relevant sensitivity figure.

2. Multiple snapshots per year – each year now has *several* measurement dates
   as well as different tenors on the credit curve.  The row that matters for
   the task is the **parallel (tenor = 0) end-of-year snapshot** for each
   year.  Other rows are distractors.

3. Extraneous tables – we introduce a completely unrelated table
   (`market_volatility_noise`) that contains random numbers.  This is pure
   noise and exists solely to increase the schema size so that agents cannot
   solve the task by simply picking the only obvious table.

The data that is *relevant* to the answer remains the same as in the minimal
version:
    • 31-Dec-2008 parallel shift    → 37.0
    • 31-Dec-2009 parallel shift    → 39.0

Everything else in the DB is superfluous for the task.

The script accepts an optional `--output` argument (default
`synthetic_finance.db`) which determines where the SQLite file will be
written.
"""

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import List, Tuple

DEFAULT_DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# SQL DDL statements
# ---------------------------------------------------------------------------

DDL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS calendar_year (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL UNIQUE
);

-- Each row represents a measurement of the revenue impact (in USD millions)
-- of a 1-basis-point widening in JPMorgan Chase credit spread under a given
-- market snapshot.
CREATE TABLE IF NOT EXISTS credit_spread_sensitivity_snapshot (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    year_id          INTEGER NOT NULL,
    snapshot_date    TEXT    NOT NULL,  -- ISO-8601 date string
    tenor_months     INTEGER NOT NULL,  -- 0 means parallel shift of full curve
    sensitivity_musd REAL    NOT NULL,  -- millions of USD revenue impact
    FOREIGN KEY (year_id) REFERENCES calendar_year(id)
);

-- Irrelevant noise table
CREATE TABLE IF NOT EXISTS market_volatility_noise (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_date   TEXT NOT NULL,
    vix_close     REAL NOT NULL
);
"""

# ---------------------------------------------------------------------------
# Helper functions for synthetic data generation
# ---------------------------------------------------------------------------

def insert_calendar_years(cur: sqlite3.Cursor, years: List[int]):
    cur.executemany(
        "INSERT OR IGNORE INTO calendar_year (year) VALUES (?)",
        [(y,) for y in years],
    )


def insert_credit_spread_snapshots(cur: sqlite3.Cursor):
    """Insert both relevant and distractor rows into the snapshot table."""
    # Fetch mapping year -> year_id
    cur.execute("SELECT id, year FROM calendar_year")
    id_map = {row[1]: row[0] for row in cur.fetchall()}

    rows: List[Tuple[int, str, int, float]] = []

    # Helper to append a row
    def add(year: int, d: date, tenor: int, value: float):
        rows.append((id_map[year], d.isoformat(), tenor, value))

    # --- Relevant rows (parallel shift, 31-Dec) ---
    add(2008, date(2008, 12, 31), 0, 37.0)
    add(2009, date(2009, 12, 31), 0, 39.0)

    # --- Distractor rows ---
    random.seed(42)
    for yr in [2007, 2008, 2009, 2010]:
        for quarter_end in [date(yr, 3, 31), date(yr, 6, 30), date(yr, 9, 30)]:
            tenor = random.choice([12, 24, 60])  # non-parallel parts of the curve
            value = random.uniform(20.0, 45.0)
            add(yr, quarter_end, tenor, round(value, 2))

    # Minor irrelevant tenor rows on 31-Dec as additional noise
    for yr in [2008, 2009]:
        for tenor in [12, 24, 60]:
            v = random.uniform(30.0, 45.0)
            add(yr, date(yr, 12, 31), tenor, round(v, 2))

    cur.executemany(
        """
        INSERT INTO credit_spread_sensitivity_snapshot
        (year_id, snapshot_date, tenor_months, sensitivity_musd)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


def insert_market_volatility_noise(cur: sqlite3.Cursor):
    """Populate the noise table with a year of fake daily VIX values."""
    start = date(2009, 1, 1)
    rows = []
    for i in range(365):
        d = start + timedelta(days=i)
        vix = random.uniform(10.0, 60.0)
        rows.append((d.isoformat(), round(vix, 2)))

    cur.executemany(
        "INSERT INTO market_volatility_noise (metric_date, vix_close) VALUES (?, ?)",
        rows,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: Path):
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    cur.executescript(DDL)

    # Core years of interest plus some distractors
    insert_calendar_years(cur, [2007, 2008, 2009, 2010])
    insert_credit_spread_snapshots(cur)
    insert_market_volatility_noise(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(DEFAULT_DB_NAME),
        help="Path of the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()
