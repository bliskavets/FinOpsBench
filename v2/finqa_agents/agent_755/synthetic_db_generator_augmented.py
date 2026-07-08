import sqlite3
import argparse
from pathlib import Path
import random
import datetime as _dt

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the DB generator introduces a richer schema and
plenty of distractors so that the path to the correct answer is no longer
trivial.

Schema (all primary-keys are INTEGER AUTOINCREMENT unless stated otherwise):

    fiscal_years
        id              PK
        year            INTEGER UNIQUE NOT NULL        -- e.g. 2013
        start_date      TEXT (ISO)  -- 01-Jan of that year
        end_date        TEXT (ISO)  -- 31-Dec of that year

    grant_types
        id              PK
        type_name       TEXT UNIQUE NOT NULL           -- "restricted_stock", "stock_options", ...

    grant_batches
        id              PK
        year_id         INTEGER NOT NULL  REFERENCES fiscal_years(id)
        type_id         INTEGER NOT NULL  REFERENCES grant_types(id)
        shares_granted  INTEGER NOT NULL                -- positive integer
        grant_date      TEXT (ISO)                      -- a random date inside the fiscal year
        description     TEXT                            -- free-form (not required for the task)

The correct answer must still be **470 625** which is the total number of
restricted-stock shares granted across 2011-2013 (inclusive).  To complicate
matters we:
  • Split each year’s grants into **multiple batches**.
  • Add *other* grant types for the same years.
  • Add additional fiscal years (2010, 2014, 2015) with their own noisy data.

An agent that naively sums all rows, or forgets to filter by grant type or
by year, will arrive at the wrong answer.
"""

# ---------------------------------------------------------------------------
# Deterministic data helpers – we don’t rely on the random module for the
# three *critical* years so that the correct answer is reproducible.
# ---------------------------------------------------------------------------

_CORRECT_RESTRICTED_STOCK_BREAKDOWN = {
    # year : list[batch_sizes]
    2011: [100_000, 85_333],          # total 185 333
    2012: [40_000, 52_729],           # total  92 729
    2013: [120_000, 72_563],          # total 192 563
}

# Extra years that are NOT part of the question (decoys)
_EXTRA_FISCAL_YEARS = [2010, 2014, 2015]

# Share ranges for completely irrelevant batches (noise)
_NOISE_BATCH_SHARE_RANGE = {
    "restricted_stock": (10_000, 150_000),
    "stock_options": (50_000, 400_000),
    "ltip_units": (1_000, 75_000),
}

# Number of *noise* batches per extra year and per type
_NOISE_BATCH_COUNT = {
    "restricted_stock": 1,   # Just one (but misleading!) RS grant in 2014-15
    "stock_options": 2,
    "ltip_units": 2,
}

###############################################################################
# Core build routine
###############################################################################

def _iso(year: int, month: int, day: int) -> str:
    return _dt.date(year, month, day).isoformat()

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Start fresh for idempotency

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys – SQLite disables them by default
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL UNIQUE,
            start_date  TEXT NOT NULL,
            end_date    TEXT NOT NULL
        );

        CREATE TABLE grant_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name   TEXT NOT NULL UNIQUE
        );

        CREATE TABLE grant_batches (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id         INTEGER NOT NULL  REFERENCES fiscal_years(id),
            type_id         INTEGER NOT NULL  REFERENCES grant_types(id),
            shares_granted  INTEGER NOT NULL,
            grant_date      TEXT NOT NULL,
            description     TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate fiscal_years (2010-2015 inclusive)
    # ------------------------------------------------------------------
    all_years = sorted(set(_CORRECT_RESTRICTED_STOCK_BREAKDOWN.keys()) | set(_EXTRA_FISCAL_YEARS))
    fiscal_year_rows = [
        (yr, _iso(yr, 1, 1), _iso(yr, 12, 31)) for yr in all_years
    ]
    cur.executemany("INSERT INTO fiscal_years (year, start_date, end_date) VALUES (?, ?, ?);", fiscal_year_rows)

    # Create mapping from year -> id for fast inserts later
    cur.execute("SELECT id, year FROM fiscal_years;")
    yearid_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate grant_types table
    # ------------------------------------------------------------------
    core_types = ["restricted_stock", "stock_options", "ltip_units"]
    cur.executemany("INSERT INTO grant_types (type_name) VALUES (?);", [(t,) for t in core_types])
    cur.execute("SELECT id, type_name FROM grant_types;")
    typeid_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the *critical* restricted-stock batches for 2011-2013
    # ------------------------------------------------------------------
    for year, batches in _CORRECT_RESTRICTED_STOCK_BREAKDOWN.items():
        for idx, shares in enumerate(batches, start=1):
            grant_date = _iso(year, random.randint(1, 12), random.randint(1, 28))
            descr = f"RS batch {idx} for FY {year} (essential data)"
            cur.execute(
                """
                INSERT INTO grant_batches (year_id, type_id, shares_granted, grant_date, description)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    yearid_map[year],
                    typeid_map["restricted_stock"],
                    shares,
                    grant_date,
                    descr,
                ),
            )

    # ------------------------------------------------------------------
    # Add *noise* / decoy batches for extra complexity
    # ------------------------------------------------------------------
    rng = random.Random(42)  # deterministic noise so that DB is reproducible

    for year in all_years:
        # Skip the already-handled critical restricted stock batches – but we
        # *can* still add extra RS batches in the decoy years (2010, 2014, 2015)
        for gtype, count in _NOISE_BATCH_COUNT.items():
            # In the core years 2011-2013 we only add *non-RS* noise
            if year in _CORRECT_RESTRICTED_STOCK_BREAKDOWN and gtype == "restricted_stock":
                continue

            for _ in range(count):
                low, high = _NOISE_BATCH_SHARE_RANGE[gtype]
                shares = rng.randint(low, high)
                grant_date = _iso(year, rng.randint(1, 12), rng.randint(1, 28))
                descr = f"NOISE – {gtype} grant in FY {year}"
                cur.execute(
                    "INSERT INTO grant_batches (year_id, type_id, shares_granted, grant_date, description)\n                     VALUES (?, ?, ?, ?, ?);",
                    (
                        yearid_map[year],
                        typeid_map[gtype],
                        shares,
                        grant_date,
                        descr,
                    ),
                )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored (overwritten if exists)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))

if __name__ == "__main__":
    main()
