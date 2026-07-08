#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py

This *augmented* version of the database generator deliberately introduces
additional indirection and distracting data so that reaching the answer
requires a multi-hop reasoning chain.

Schema overview (all dates are stored as ISO-8601 strings YYYY-MM-DD)
--------------------------------------------------------------------
1. share_issuance
       date TEXT
       category TEXT   -- e.g. "issued", "treasury", "preferred_A", ...
       quantity INTEGER
       PRIMARY KEY (date, category)

   Outstanding *common* shares for any given date are computed as:
       issued – treasury
   (Only the two categories above are required for the correct answer, but we
    also insert several irrelevant categories to increase complexity.)

2. holder_registry
       date TEXT
       holder_type TEXT   -- "registered", "street", ...
       count INTEGER
       PRIMARY KEY (date, holder_type)

   The task only needs the row (2016-02-19, "registered") but extra rows are
   inserted to act as decoys.

3. price_history   (completely irrelevant to the task – pure noise)
       date TEXT PRIMARY KEY
       close REAL

4. corporate_actions   (also noise)
       action_id INTEGER PRIMARY KEY AUTOINCREMENT
       date TEXT
       description TEXT

The row that ultimately matters is stored as *two* rows inside the
`share_issuance` table ("issued" and "treasury") plus one row in
`holder_registry`.  The numbers exactly reproduce the ones from the scenario
so the final answer remains 2,666,022 (rounded).

Usage
-----
$ python synthetic_db_generator_augmented.py  # creates synthetic_finance.db
$ python synthetic_db_generator_augmented.py --output path/to/db.sqlite
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Core constants taken from the scenario – **do not change** because the
# downstream tooling (and the ground-truth answer) depend on them.
# ---------------------------------------------------------------------------
SNAPSHOT_DATE = "2016-02-19"
OUTSTANDING_SHARES = 423_897_556
REGISTERED_HOLDERS = 159

# We split outstanding shares into *issued* minus *treasury* to force the
# agent (and our own solution script) to perform an additional arithmetic
# step.  Any pair of numbers whose difference equals `OUTSTANDING_SHARES` is
# acceptable – we pick nice round figures.
ISSUED_SHARES = 450_000_000
TREASURY_SHARES = ISSUED_SHARES - OUTSTANDING_SHARES  # 26_102_444

# ---------------------------------------------------------------------------
# Schema creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # share_issuance ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_issuance (
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            PRIMARY KEY (date, category)
        );
        """
    )

    # holder_registry --------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS holder_registry (
            date TEXT NOT NULL,
            holder_type TEXT NOT NULL,
            count INTEGER NOT NULL,
            PRIMARY KEY (date, holder_type)
        );
        """
    )

    # price_history (noise) --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS price_history (
            date TEXT PRIMARY KEY,
            close REAL NOT NULL
        );
        """
    )

    # corporate_actions (noise) ---------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS corporate_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT NOT NULL
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_core_rows(conn: sqlite3.Connection) -> None:
    """Insert the *essential* rows required by the ground-truth solution."""
    cur = conn.cursor()
    # share_issuance – two rows (issued & treasury) for 2016-02-19 ------------
    cur.executemany(
        """
        INSERT OR REPLACE INTO share_issuance (date, category, quantity)
        VALUES (?, ?, ?);
        """,
        [
            (SNAPSHOT_DATE, "issued", ISSUED_SHARES),
            (SNAPSHOT_DATE, "treasury", TREASURY_SHARES),
        ],
    )

    # holder_registry – registered + a decoy "street" holder row -------------
    cur.executemany(
        """
        INSERT OR REPLACE INTO holder_registry (date, holder_type, count)
        VALUES (?, ?, ?);
        """,
        [
            (SNAPSHOT_DATE, "registered", REGISTERED_HOLDERS),
            (SNAPSHOT_DATE, "street", 10_000),  # irrelevant noise
        ],
    )
    conn.commit()


def insert_noise_rows(conn: sqlite3.Connection) -> None:
    """Add a bunch of random rows that are *not* required to answer the task."""
    rng = random.Random(42)  # deterministic noise for reproducibility
    cur = conn.cursor()

    # Insert price history for +/- 30 days around the snapshot date ----------
    base = date.fromisoformat(SNAPSHOT_DATE)
    for offset in range(-30, 31):
        day = base + timedelta(days=offset)
        # Skip the already inserted snapshot date – it is still noise here but
        # no need to duplicate.
        if day.isoformat() == SNAPSHOT_DATE:
            continue
        close_price = round(rng.uniform(70, 120), 2)
        cur.execute(
            "INSERT OR REPLACE INTO price_history (date, close) VALUES (?, ?);",
            (day.isoformat(), close_price),
        )

    # Insert corporate actions (purely decorative) --------------------------
    corporate_events = [
        ("2015-05-15", "2:1 stock split"),
        ("2014-03-28", "Series A preferred issued"),
        ("2015-09-14", "Series B preferred issued"),
        ("2016-12-01", "Share repurchase programme announced"),
    ]
    cur.executemany(
        "INSERT INTO corporate_actions (date, description) VALUES (?, ?);",
        corporate_events,
    )

    # Insert additional share_issuance noise rows for several other dates ----
    random_dates = [
        (base - timedelta(days=365)).isoformat(),  # exactly 1 year earlier
        (base - timedelta(days=180)).isoformat(),
        (base + timedelta(days=90)).isoformat(),
        (base + timedelta(days=200)).isoformat(),
    ]
    for d in random_dates:
        issued = rng.randint(440_000_000, 460_000_000)
        treasury = rng.randint(15_000_000, 35_000_000)
        # Some extra, irrelevant categories
        preferred = rng.randint(20_000_000, 25_000_000)
        cur.executemany(
            "INSERT OR REPLACE INTO share_issuance (date, category, quantity) VALUES (?, ?, ?);",
            [
                (d, "issued", issued),
                (d, "treasury", treasury),
                (d, "preferred_A", preferred),
            ],
        )

        # Corresponding holder registry noise
        registered = rng.randint(140, 170)
        street = rng.randint(8_000, 15_000)
        cur.executemany(
            "INSERT OR REPLACE INTO holder_registry (date, holder_type, count) VALUES (?, ?, ?);",
            [
                (d, "registered", registered),
                (d, "street", street),
            ],
        )

    conn.commit()

# ---------------------------------------------------------------------------
# main ----------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (overwritten).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Re-create database from scratch each time for determinism.
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_core_rows(conn)
        insert_noise_rows(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
