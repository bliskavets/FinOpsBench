"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer SQLite database that mimics a multi-segment, multi-currency
finance data warehouse.  The schema intentionally splits information across
several tables so that an agent must perform more hops to recover the numbers
needed for the benchmark question.

Schema
======
1. segments
   id        INTEGER  PK
   name      TEXT     (full marketing name of the segment)
   region    TEXT     (high-level geography key word)

2. financials
   id            INTEGER  PK
   segment_id    INTEGER  FK → segments(id)
   fiscal_year   INTEGER
   net_sales     REAL     (local-currency value)
   currency      TEXT      (ISO code)

3. fx_rates
   id         INTEGER PK
   year       INTEGER
   currency   TEXT     (ISO code)
   usd_rate   REAL     (# local currency units per 1 USD)

Only *Metal Beverage Packaging, Europe* is required to answer the benchmark,
but a handful of extra "distractor" segments and fake FX rates are inserted to
increase the search space.
"""

from __future__ import annotations

import argparse
import os
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_DB_DEFAULT = "synthetic_finance.db"
_RANDOM_SEED = 17  # Deterministic filler rows


# ---------------------------------------------------------------------------
# DDL helpers
# ---------------------------------------------------------------------------

def _drop_if_exists(db_path: str):
    path = Path(db_path)
    if path.exists():
        path.unlink()


def _connect(db_path: str) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL,
            region TEXT NOT NULL
        );

        CREATE TABLE financials (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id   INTEGER NOT NULL REFERENCES segments(id),
            fiscal_year  INTEGER NOT NULL,
            net_sales    REAL    NOT NULL,
            currency     TEXT    NOT NULL
        );

        CREATE TABLE fx_rates (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            year      INTEGER NOT NULL,
            currency  TEXT    NOT NULL,
            usd_rate  REAL    NOT NULL,
            UNIQUE(year, currency)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Seed (deterministic) data generation
# ---------------------------------------------------------------------------

def _insert_segments(cur: sqlite3.Cursor) -> int:
    """Insert canonical & distractor segments.  Return the ID of the target
    'Metal Beverage Packaging, Europe' record (used later when seeding the
    financials table).
    """
    segments: List[Tuple[str, str]] = [
        ("Metal Beverage Packaging, Europe", "Europe"),  # <- **target**
        ("Metal Beverage Packaging, Americas", "Americas"),
        ("Food Can Packaging, Europe", "Europe"),
        ("Aerospace Systems", "Global"),
    ]

    cur.executemany("INSERT INTO segments (name, region) VALUES (?, ?);", segments)
    # Fetch ID for the target segment
    cur.execute(
        "SELECT id FROM segments WHERE name = ?;",
        ("Metal Beverage Packaging, Europe",),
    )
    (target_id,) = cur.fetchone()
    return target_id


def _insert_fx_rates(cur: sqlite3.Cursor):
    """Insert a minimal set of FX rates for USD and EUR (plus some noise)."""
    fx_rows: List[Tuple[int, str, float]] = []
    for y in (2008, 2009, 2010):
        # USD to USD = 1 for all years (identity)
        fx_rows.append((y, "USD", 1.0))
        # EUR: rough historical averages — not crucial; only distractor
        eur_rate = {2008: 0.68, 2009: 0.72, 2010: 0.75}[y]
        fx_rows.append((y, "EUR", eur_rate))
        # Random fictional currency to add noise
        fx_rows.append((y, "FOO", random.uniform(0.4, 1.6)))

    cur.executemany(
        "INSERT INTO fx_rates (year, currency, usd_rate) VALUES (?, ?, ?);",
        fx_rows,
    )


def _insert_financials(cur: sqlite3.Cursor, target_segment_id: int):
    """Insert true data for the target segment and fabricated data for others."""
    # True benchmark data (already USD millions)
    true_rows = [
        (target_segment_id, 2008, 1868.7, "USD"),
        (target_segment_id, 2009, 1739.5, "USD"),
        (target_segment_id, 2010, 1697.6, "USD"),
    ]

    cur.executemany(
        "INSERT INTO financials (segment_id, fiscal_year, net_sales, currency) "
        "VALUES (?, ?, ?, ?);",
        true_rows,
    )

    # ---------------------------------------------------------------------
    # Distractor data (generated deterministically for reproducibility)
    # ---------------------------------------------------------------------
    random.seed(_RANDOM_SEED)

    # Helper to generate plausible time-series for a fake segment
    def gen_series(base: float) -> List[Tuple[int, float]]:
        series = []
        value = base
        for year in range(2008, 2013):
            # Random walk with ±8 % yearly change
            change = random.uniform(-0.08, 0.08)
            value *= 1.0 + change
            series.append((year, round(value, 1)))
        return series

    # Map segment names → their currencies so we can vary
    cur.execute("SELECT id, name FROM segments WHERE id != ?;", (target_segment_id,))
    for seg_id, name in cur.fetchall():
        currency = "EUR" if "Europe" in name else "USD"
        base = random.uniform(1000.0, 2500.0)
        for year, sales in gen_series(base):
            cur.execute(
                "INSERT INTO financials (segment_id, fiscal_year, net_sales, currency) "
                "VALUES (?, ?, ?, ?);",
                (seg_id, year, sales, currency),
            )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=_DB_DEFAULT,
        help="Path where the SQLite file will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    _drop_if_exists(args.output)
    conn = _connect(args.output)
    try:
        _create_schema(conn)
        cur = conn.cursor()
        target_id = _insert_segments(cur)
        _insert_fx_rates(cur)
        _insert_financials(cur, target_id)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
