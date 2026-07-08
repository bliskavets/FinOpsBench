#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the original simple version.  The goal
is to add indirection and "distractor" data so that retrieving the final answer
requires (at minimum) an extra join/hop.

Schema (ER-style) – all amounts are expressed in US$ billions
-----------------------------------------------------------------
1. transaction_category
    category_id     INTEGER  PRIMARY KEY
    code            TEXT     UNIQUE NOT NULL  -- e.g. "PUR", "SAL", "TRF"
    description     TEXT

2. sfas140_yearly_notional
    year            INTEGER  NOT NULL  -- calendar year (e.g. 2003)
    category_id     INTEGER  NOT NULL  -- FK -> transaction_category.category_id
    notional_billion REAL    NOT NULL
    PRIMARY KEY (year, category_id)

3. other_metrics  (distractor table – *not* needed for the answer)
    metric_id       INTEGER PRIMARY KEY
    year            INTEGER
    metric_name     TEXT
    metric_value    REAL

Why this design?
----------------
* The actual information needed to compute the answer lives in table (2), but
  retrieving it meaningfully first requires mapping the human concept
  "purchases under SFAS 140" to its code – e.g. "PUR" – via table (1).
* The presence of table (3) and extra rows/years act as red-herrings.

Usage
-----
$ python synthetic_db_generator_augmented.py --output synthetic_finance.db

Running the script multiple times is safe: the previous file (if any) is
removed so that the DB is rebuilt from scratch and remains deterministic.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Data constants – change here if you want to tweak the synthetic dataset
# ---------------------------------------------------------------------------
CATEGORIES = [
    (1, "PUR", "Purchases accounted for under SFAS 140"),
    (2, "SAL", "Sales accounted for under SFAS 140"),
    (3, "TRF", "Transfers not directly relevant to the asked question"),
]

# (year, category_id, notional_billion)
YEARLY_NOTIONAL = [
    # --- primary years of interest ---
    (2003, 1, 15.0),  # purchases
    (2003, 2, 8.0),   # sales
    (2003, 3, 2.0),   # irrelevant transfers

    # --- distractor years (could tempt the agent) ---
    (2002, 1, 8.0),
    (2002, 2, 13.0),
    (2002, 3, 1.5),
    (2004, 1, 11.0),
    (2004, 2, 9.5),
]

# Some random extra metrics to clutter the DB.
OTHER_METRICS = [
    (1, 2003, "average_collateral_value", 210.0),
    (2, 2003, "repledged_collateral", 197.0),
    (3, 2002, "average_collateral_value", 198.0),
    (4, 2004, "repledged_collateral", 205.0),
]


# ---------------------------------------------------------------------------
# DB builder
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: Path) -> None:
    """Create a brand-new SQLite database at *db_path* containing the schema
    and synthetic data defined above.
    """
    # Start from a clean slate every time for reproducibility.
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-keys just in case (off by default in SQLite).
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # 1. transaction_category
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE transaction_category (
            category_id     INTEGER PRIMARY KEY,
            code            TEXT UNIQUE NOT NULL,
            description     TEXT
        );
        """
    )

    cur.executemany(
        "INSERT INTO transaction_category (category_id, code, description) VALUES (?, ?, ?);",
        CATEGORIES,
    )

    # ------------------------------------------------------------------
    # 2. sfas140_yearly_notional
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE sfas140_yearly_notional (
            year             INTEGER NOT NULL,
            category_id      INTEGER NOT NULL,
            notional_billion REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES transaction_category(category_id)
        );
        """
    )

    cur.executemany(
        "INSERT INTO sfas140_yearly_notional (year, category_id, notional_billion) VALUES (?, ?, ?);",
        YEARLY_NOTIONAL,
    )

    # ------------------------------------------------------------------
    # 3. other_metrics (distractor)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE other_metrics (
            metric_id    INTEGER PRIMARY KEY,
            year         INTEGER,
            metric_name  TEXT,
            metric_value REAL
        );
        """
    )

    cur.executemany(
        "INSERT INTO other_metrics (metric_id, year, metric_name, metric_value) VALUES (?, ?, ?, ?);",
        OTHER_METRICS,
    )

    # Finalize
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved",
    )
    args = parser.parse_args()

    build_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
