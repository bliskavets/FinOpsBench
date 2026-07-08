import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator builds a richer schema that
requires an additional level of indirection (and therefore extra hops) to
recover the two key facts needed for the task:

    • the absolute number of shares that *vested* in 2009; and
    • the weighted-average market value per share for those 2009 vestings.

Schema overview
===============
1. movement_types
       id              INTEGER PRIMARY KEY
       code            TEXT UNIQUE      -- e.g. 'vested', 'new', ...
       description     TEXT

2. award_movements_aug
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       year            INTEGER NOT NULL
       movement_type   INTEGER NOT NULL REFERENCES movement_types(id)
       absolute_shares INTEGER NOT NULL CHECK (absolute_shares >= 0)

3. price_metrics
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       year            INTEGER NOT NULL
       metric          TEXT    NOT NULL  -- e.g. 'wa_mv_vesting' (weighted-avg…)
       value           REAL    NOT NULL

4. misc_noise  (pure distraction; never used in a correct solution)
       id              INTEGER PRIMARY KEY
       note            TEXT

Compared with the *minimal* database, the answer now requires:
   1. Resolving the textual movement_type ("vested") to its numeric id.
   2. Fetching the row in award_movements_aug for that movement_type & year.
   3. Retrieving the appropriate price_metrics row.
   4. Multiplying.

Additional non-answer rows (other years, other movement types, misc noise)
are inserted to increase the search space and make the task more challenging
for an autonomous agent.
"""

DEFAULT_DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions to populate the DB with *plausible but irrelevant* noise.
# ---------------------------------------------------------------------------

def _random_shares(mean: int) -> int:
    """Return a pseudo-random share count around *mean* for dummy rows."""
    # +/- 20 % variation
    delta = int(mean * 0.2)
    return max(1, random.randint(mean - delta, mean + delta))


def _insert_noise_movements(cur: sqlite3.Cursor, years: List[int], mtype_id: int):
    """Insert random award movements for the given years (noise)."""
    for yr in years:
        cur.execute(
            "INSERT INTO award_movements_aug (year, movement_type, absolute_shares) VALUES (?,?,?);",
            (yr, mtype_id, _random_shares(50_000_000)),
        )


def _insert_noise_prices(cur: sqlite3.Cursor, years: List[int]):
    for yr in years:
        # Make up a price between 2 and 50 dollars
        price = round(random.uniform(2, 50), 2)
        cur.execute(
            "INSERT INTO price_metrics (year, metric, value) VALUES (?,?,?);",
            (yr, "wa_mv_vesting", price),
        )

# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS movement_types (
            id          INTEGER PRIMARY KEY,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS award_movements_aug (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            movement_type   INTEGER NOT NULL REFERENCES movement_types(id),
            absolute_shares INTEGER NOT NULL CHECK (absolute_shares >= 0)
        );

        CREATE TABLE IF NOT EXISTS price_metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            metric  TEXT    NOT NULL,
            value   REAL    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS misc_noise (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            note TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference data – movement_types
    # ------------------------------------------------------------------
    movement_types = [
        (1, "unvested_open", "Opening balance of unvested awards"),
        (2, "new", "New awards granted"),
        (3, "cancelled", "Cancelled awards"),
        (4, "deleted", "Deleted awards (e.g., rounding)",),
        (5, "vested", "Awards that vested during the period"),
        (6, "unvested_close", "Closing balance of unvested awards"),
    ]
    cur.executemany("INSERT OR IGNORE INTO movement_types VALUES (?,?,?);", movement_types)

    # Helper: map code -> id for inserts
    code_to_id = {code: m_id for m_id, code, _ in movement_types}

    # ------------------------------------------------------------------
    # Insert the *real* rows required for the answer (year 2009)
    # ------------------------------------------------------------------
    core_movements_2009 = [
        (2009, "unvested_open", 226_210_859),
        (2009, "new", 162_193_923),
        (2009, "cancelled", 51_873_773),
        (2009, "deleted", 568_377),
        (2009, "vested", 148_011_884),  # critical row
        (2009, "unvested_close", 187_950_748),
    ]

    for year, code, shares in core_movements_2009:
        cur.execute(
            "INSERT INTO award_movements_aug (year, movement_type, absolute_shares) VALUES (?,?,?);",
            (year, code_to_id[code], shares),
        )

    cur.execute(
        "INSERT INTO price_metrics (year, metric, value) VALUES (?,?,?);",
        (2009, "wa_mv_vesting", 3.64),
    )

    # ------------------------------------------------------------------
    # Insert *noise* rows for other years and metrics to increase complexity
    # ------------------------------------------------------------------
    other_years = [2006, 2007, 2008, 2010, 2011]
    random.seed(42)  # deterministic generation – easier regression tests

    # Noise movements for each type, each year
    for code in ["unvested_open", "new", "cancelled", "deleted", "vested", "unvested_close"]:
        _insert_noise_movements(cur, other_years, code_to_id[code])

    # Noise price metrics (same metric key) for other years
    _insert_noise_prices(cur, other_years)

    # Miscellaneous noise notes
    cur.executemany(
        "INSERT INTO misc_noise (note) VALUES (?);",
        [(f"irrelevant_note_{i}",) for i in range(1, 21)],
    )

    # Indexes for speed (even though DB is tiny, best practice)
    cur.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_movements_year_type ON award_movements_aug(year, movement_type);
        CREATE INDEX IF NOT EXISTS idx_price_year_metric    ON price_metrics(year, metric);
        """
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_NAME,
        help="Path to the sqlite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_db(db_path)


if __name__ == "__main__":
    main()
