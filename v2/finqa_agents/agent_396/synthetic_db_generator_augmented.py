#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

This *augmented* generator builds a significantly richer SQLite database than
its minimal predecessor so that an agent must navigate a more involved schema
and larger data volume before it can obtain the two numbers required to answer
our question:
    "for 2012 quarterly residential mortgage repurchase claims, what was the
     change in millions between originations from first and second quarter of
     2007?"

Design goals of the augmented database
--------------------------------------
1. Normalised schema – balances are split across several tables
   (vintages, quarter_ends, investor_types, repurchase_claims).
2. Noise – many additional vintages, quarters and investor-type rows are
   inserted with random figures so that a naïve breadth-first search is likely
   to get distracted.
3. Multi-row aggregation – the *total* balance for a given vintage/quarter is
   the SUM of individual rows (one per investor type).  The agent therefore
   needs a dedicated helper tool (exposed in *tools_augmented.py*) rather than
   a trivial “SELECT …” on a single table.

Key factual data preserved
--------------------------
• 2007 vintage, 31-Mar-2012 quarter end  →  100  (split 60 / 40)
• 2007 vintage, 31-Dec-2011 quarter end  →   90  (split 55 / 35)

Everything else is decorative.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, Tuple

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
_DB_DEFAULT_PATH = "synthetic_finance.db"

# Keep the RNG deterministic so that repeated generations produce byte-for-byte
# identical databases.  This is important for automated grading.
_RANDOM_SEED = 42
random.seed(_RANDOM_SEED)

# Investor categories found in many securitisation disclosures
INVESTOR_TYPES = [
    "FNMA",
    "FHLMC",
    "GNMA",
    "Private/Other",
]

# Vintages we will create noise for (2004-2009)
VINTAGE_YEARS = list(range(2004, 2010))

# Quarter ends we will populate (a subset around the period in the narrative)
_QUARTER_END_ISO_DATES: Dict[Tuple[int, int], str] = {}
for yr in (2011, 2012):
    _QUARTER_END_ISO_DATES[(yr, 1)] = f"{yr}-03-31"
    _QUARTER_END_ISO_DATES[(yr, 2)] = f"{yr}-06-30"
    _QUARTER_END_ISO_DATES[(yr, 3)] = f"{yr}-09-30"
    _QUARTER_END_ISO_DATES[(yr, 4)] = f"{yr}-12-31"


# ----------------------------------------------------------------------------
# Helper routines
# ----------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables (drops any existing ones first)."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS repurchase_claims;
        DROP TABLE IF EXISTS investor_types;
        DROP TABLE IF EXISTS quarter_ends;
        DROP TABLE IF EXISTS vintages;

        CREATE TABLE vintages (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE quarter_ends (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            date_iso TEXT    NOT NULL UNIQUE,
            year     INTEGER NOT NULL,
            quarter  INTEGER NOT NULL
        );

        CREATE TABLE investor_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE repurchase_claims (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            vintage_id       INTEGER NOT NULL,
            quarter_id       INTEGER NOT NULL,
            investor_type_id INTEGER NOT NULL,
            balance_millions INTEGER NOT NULL,
            FOREIGN KEY (vintage_id)       REFERENCES vintages(id),
            FOREIGN KEY (quarter_id)       REFERENCES quarter_ends(id),
            FOREIGN KEY (investor_type_id) REFERENCES investor_types(id)
        );
        """
    )


def _populate_static_dimension_tables(cur: sqlite3.Cursor) -> None:
    """Fill *vintages*, *quarter_ends* and *investor_types* tables."""

    # Vintages
    cur.executemany("INSERT INTO vintages(year) VALUES (?);", [(y,) for y in VINTAGE_YEARS])

    # Quarter-ends
    rows_qe = [
        (iso, yr, qtr) for (yr, qtr), iso in _QUARTER_END_ISO_DATES.items()
    ]
    cur.executemany(
        "INSERT INTO quarter_ends(date_iso, year, quarter) VALUES (?,?,?);",
        rows_qe,
    )

    # Investor types
    cur.executemany(
        "INSERT INTO investor_types(name) VALUES (?);",
        [(name,) for name in INVESTOR_TYPES],
    )


def _id(cur: sqlite3.Cursor, table: str, column: str, value) -> int:
    """Utility to fetch the surrogate key for *value* in *table.column*."""
    row = cur.execute(
        f"SELECT id FROM {table} WHERE {column} = ?;",
        (value,),
    ).fetchone()
    if row is None:
        raise KeyError(f"Value {value!r} not found in {table}.{column}")
    return int(row[0])


def _insert_noise_for_vintage(cur: sqlite3.Cursor, vintage_year: int) -> None:
    """Insert random balances for *all* quarter-ends for a given vintage.

    The randomness does *not* include the two authoritative data points
    (100 & 90) for the 2007 vintage – those are handled separately.
    """

    vintage_id = _id(cur, "vintages", "year", vintage_year)

    investor_ids = [
        _id(cur, "investor_types", "name", name) for name in INVESTOR_TYPES
    ]

    for (yr, qtr), iso in _QUARTER_END_ISO_DATES.items():
        quarter_id = _id(cur, "quarter_ends", "date_iso", iso)
        for inv_id in investor_ids:
            # Skip insertion if this is the authoritative 2007 datapoint that
            # will be loaded later.
            if vintage_year == 2007 and iso in ("2012-03-31", "2011-12-31"):
                continue

            bal = random.randint(5, 250)  # millions
            cur.execute(
                """
                INSERT INTO repurchase_claims(
                    vintage_id, quarter_id, investor_type_id, balance_millions
                ) VALUES (?,?,?,?);
                """,
                (vintage_id, quarter_id, inv_id, bal),
            )


def _insert_authoritative_rows(cur: sqlite3.Cursor) -> None:
    """Insert the data rows *necessary* for answering the question."""

    # Mapping investor split – designed so that FNMA+Private sums to total of
    # 100 (for 2012-Q1) and 90 (for 2011-Q4).
    authoritative_data = [
        # vintage, date_iso, investor_name, balance
        (2007, "2012-03-31", "FNMA",            60),
        (2007, "2012-03-31", "Private/Other",    40),
        (2007, "2011-12-31", "FNMA",            55),
        (2007, "2011-12-31", "Private/Other",    35),
    ]

    for vintage_year, iso, inv_name, bal in authoritative_data:
        cur.execute(
            """
            INSERT INTO repurchase_claims(vintage_id, quarter_id, investor_type_id, balance_millions)
            VALUES (
                (SELECT id FROM vintages WHERE year = ?),
                (SELECT id FROM quarter_ends WHERE date_iso = ?),
                (SELECT id FROM investor_types WHERE name = ?),
                ?
            );
            """,
            (vintage_year, iso, inv_name, bal),
        )


def build_augmented_database(db_path: Path) -> None:
    """Create/overwrite *db_path* with the augmented schema and data."""

    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _populate_static_dimension_tables(cur)

        # Insert noise for all vintages first (will skip authoritative rows)
        for yr in VINTAGE_YEARS:
            _insert_noise_for_vintage(cur, yr)

        # Insert the true numbers *after* the noise so we know they exist.
        _insert_authoritative_rows(cur)

        conn.commit()


# ----------------------------------------------------------------------------
# CLI entry point
# ----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite DB."
    )
    parser.add_argument(
        "--output",
        default=_DB_DEFAULT_PATH,
        help="Path where the database file will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(Path(args.output))
