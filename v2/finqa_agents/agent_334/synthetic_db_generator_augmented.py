#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py – Step 5 (augmented environment)

This generator builds a *richer* SQLite database than the minimal one created
in step 2.  Additional tables, extra (irrelevant) records and a slightly more
normalized schema are introduced so that the path to the correct answer is
longer and therefore harder for a naïve agent to discover.

Key points:
1.  The core data required to answer the question remains intact:
        – Equity 10 % sensitivity for 2013 ⇒ 2256 (millions)
        – Total  10 % sensitivity for 2013 ⇒ 3778 (millions)
2.  Data are now split across two tables (`asset_categories`,
    `sensitivity_measures`).  Agents have to resolve *category → id* first and
    then query the amounts by id.
3.  Several decoy categories (commodities, fx, derivatives, etc.) and unrelated
    tables (`macro_factors`, `daily_prices`) are inserted to increase search
    space and add distractions.

The resulting file is written to the path supplied via `--output` (defaults to
`synthetic_finance.db`).
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, timedelta
from typing import Dict, List, Tuple

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables for the augmented finance schema."""

    conn.executescript(
        """
        BEGIN;

        CREATE TABLE IF NOT EXISTS asset_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,   -- e.g. "equity"
            asset_type  TEXT NOT NULL,          -- broader type (equity, debt, etc.)
            description TEXT
        );

        -- Normalised table for market-risk sensitivity measures.
        CREATE TABLE IF NOT EXISTS sensitivity_measures (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            measure     TEXT NOT NULL,          -- e.g. "10pct", "var"
            amount      REAL NOT NULL,          -- in millions
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );

        /* ---------- NOISE / DECOY STRUCTURES ---------- */
        CREATE TABLE IF NOT EXISTS macro_factors (
            year        INTEGER PRIMARY KEY,
            gdp_growth  REAL,
            inflation   REAL,
            unemployment REAL
        );

        CREATE TABLE IF NOT EXISTS daily_prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            trade_date  TEXT NOT NULL,
            closing_px  REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );

        COMMIT;
        """
    )


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

CATEGORY_ROWS: List[Tuple[str, str, str]] = [
    ("equity", "equity", "Private & restricted public equity securities"),
    ("debt", "debt", "Corporate mezzanine & senior debt instruments"),
    ("total", "aggregate", "Aggregate of all asset categories"),
    # --------- decoy categories ---------
    ("commodities", "commodities", "Precious metals, energy, agriculture"),
    ("derivatives", "derivatives", "OTC & exchange-traded derivatives"),
    ("fx", "foreign_exchange", "Currency positions"),
]

# Core 10 % sensitivity data (truthful values) indexed by (category, year)
CORE_SENSITIVITY: Dict[Tuple[str, int], float] = {
    ("equity", 2013): 2256.0,
    ("equity", 2012): 2471.0,
    ("debt", 2013): 1522.0,
    ("debt", 2012): 1676.0,
    ("total", 2013): 3778.0,
    ("total", 2012): 4147.0,
}

# Fake / decoy sensitivity amounts (plausible random numbers) – they are not
# needed to solve the task but make the dataset look more realistic.
DECOY_SENSITIVITY_YEARS = [2011, 2012, 2013, 2014]


def populate_asset_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert asset categories and return mapping *name → id*."""
    mapping: Dict[str, int] = {}

    for name, asset_type, desc in CATEGORY_ROWS:
        cur = conn.execute(
            """
            INSERT INTO asset_categories (name, asset_type, description)
            VALUES (?, ?, ?)
            RETURNING id;
            """,
            (name, asset_type, desc),
        )
        (cat_id,) = cur.fetchone()
        mapping[name] = cat_id

    conn.commit()
    return mapping


def populate_sensitivity_measures(conn: sqlite3.Connection, cat_id_map: Dict[str, int]) -> None:
    """Populate the *sensitivity_measures* table with both core and decoy data."""

    rows: List[Tuple[int, int, str, float]] = []

    # 1. Insert the *true* numbers needed for the task
    for (cat_name, yr), amount in CORE_SENSITIVITY.items():
        rows.append((cat_id_map[cat_name], yr, "10pct", amount))

    # 2. Insert decoy sensitivity data for other categories / measures
    rnd = random.Random(42)  # deterministic noise

    for cat_name in cat_id_map.keys():
        if cat_name in {"equity", "debt", "total"}:
            continue  # already covered by core loop above (for 2012-2013)
        for yr in DECOY_SENSITIVITY_YEARS:
            # Generate some fake but plausible amounts (in millions)
            amount = rnd.uniform(200, 2000)
            rows.append((cat_id_map[cat_name], yr, "10pct", round(amount, 2)))

    # Additional decoy: insert VAR numbers for all categories/years
    for cat_name, cat_id in cat_id_map.items():
        for yr in DECOY_SENSITIVITY_YEARS:
            amount = rnd.uniform(50, 500)
            rows.append((cat_id, yr, "var", round(amount, 2)))

    conn.executemany(
        """
        INSERT INTO sensitivity_measures (category_id, year, measure, amount)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_macro_factors(conn: sqlite3.Connection) -> None:
    """Fill the *macro_factors* table with random but realistic-looking values."""
    rnd = random.Random(2024)
    for yr in range(2010, 2015):
        gdp = rnd.uniform(1.0, 4.0)
        inflation = rnd.uniform(0.5, 3.5)
        unemp = rnd.uniform(4.0, 10.0)
        conn.execute(
            "INSERT OR REPLACE INTO macro_factors (year, gdp_growth, inflation, unemployment) VALUES (?, ?, ?, ?);",
            (yr, round(gdp, 2), round(inflation, 2), round(unemp, 2)),
        )
    conn.commit()


def populate_daily_prices(conn: sqlite3.Connection, cat_id_map: Dict[str, int]) -> None:
    """Generate daily closing prices for decoy use; *not* required for the task."""
    rnd = random.Random(7)
    start_date = date(2013, 1, 1)
    for cat_name, cat_id in cat_id_map.items():
        price = rnd.uniform(80, 250)
        for day in range(30):  # only first 30 days of Jan 2013 – plenty for noise
            dt = start_date + timedelta(days=day)
            # Simple random walk
            price += rnd.uniform(-2, 2)
            price = max(10, price)
            conn.execute(
                "INSERT INTO daily_prices (category_id, trade_date, closing_px) VALUES (?, ?, ?);",
                (cat_id, dt.isoformat(), round(price, 2)),
            )
    conn.commit()


# ----------------------------------------------------------------------------
# Main entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB with a more complex schema.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cat_id_map = populate_asset_categories(conn)
        populate_sensitivity_measures(conn, cat_id_map)
        populate_macro_factors(conn)
        populate_daily_prices(conn, cat_id_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
