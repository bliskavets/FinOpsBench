"""
synthetic_db_generator_augmented.py
===================================
Builds a *richer* sqlite database than the minimal one created in the first
iteration.  The goal is to make the environment less trivial for an external
reasoning agent while still keeping the ground-truth path to the answer intact
—but slightly longer.

Key design decisions for the augmented DB
----------------------------------------
1.  **Multi-table split.**  Instead of a single table, information relevant to
    investing-activity cash flows is now distributed across:
        a) `categories`     – lookup table ("investing", "operating", …)
        b) `annual_amounts` – amount per (year, category)
        c) `yoy_changes`    – *year-over-year* change for a category

2.  **No direct 2010 amount row.**  We deliberately *omit* the 2010
    `annual_amounts` row for the *investing* category.  Therefore the only
    reliable way to reconstruct the 2010 figure is:
        (2011 amount) – (change 2010→2011)  →  587 – 122 = 465

3.  **Distractor data.**  Extra rows for other categories and years are
    inserted to increase the search space and potential traps for the agent.

Running
-------
python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Deterministic randomness for reproducibility (distractor data only)
# ---------------------------------------------------------------------------
_RANDOM_SEED = 42
random.seed(_RANDOM_SEED)

def _rand_amount(low: int, high: int) -> float:
    """Return a random float (1-decimal) within [low, high]."""
    return round(random.uniform(low, high), 1)

# ---------------------------------------------------------------------------
# *True* data extracted / derived from scenario
# ---------------------------------------------------------------------------
INVESTING_2011 = 587.0        # net cash used (out-flow) in 2011, $m
INVESTING_2012 = 3245.0       # 2012 value
YOY_2010_TO_2011 = 122.0      # increase (2011 – 2010)
YOY_2011_TO_2012 = 2658.0     # increase (2012 – 2011)

# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_db(path: str = "synthetic_finance.db") -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign-keys (off by default in sqlite3 Python bindings)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS annual_amounts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            amount_mil    REAL    NOT NULL,
            description   TEXT,
            UNIQUE (year, category_id),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        );

        -- change_mil = amount(year_to) − amount(year_from)
        CREATE TABLE IF NOT EXISTS yoy_changes (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year_from     INTEGER NOT NULL,
            year_to       INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            change_mil    REAL NOT NULL,
            description   TEXT,
            UNIQUE (year_from, year_to, category_id),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate categories
    # ------------------------------------------------------------------
    categories = ["investing", "operating", "financing"]
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name) VALUES (?);",
        [(c,) for c in categories],
    )

    # Map name → id for convenience
    cur.execute("SELECT id, name FROM categories;")
    CAT_ID: Dict[str, int] = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # TRUE rows for *investing* category (2011, 2012 only)
    # ------------------------------------------------------------------
    investing_rows: List[Tuple[int, int, float, str]] = [
        (
            2011,
            CAT_ID["investing"],
            INVESTING_2011,
            "Net cash used in investing activities – derived from scenario",
        ),
        (
            2012,
            CAT_ID["investing"],
            INVESTING_2012,
            "Net cash used in investing activities – derived from scenario",
        ),
    ]
    cur.executemany(
        """INSERT OR IGNORE INTO annual_amounts
               (year, category_id, amount_mil, description)
               VALUES (?, ?, ?, ?);""",
        investing_rows,
    )

    # ------------------------------------------------------------------
    # YoY change rows for investing
    # ------------------------------------------------------------------
    yoy_rows: List[Tuple[int, int, int, float, str]] = [
        (
            2010,
            2011,
            CAT_ID["investing"],
            YOY_2010_TO_2011,
            "Increase in cash used from 2010 to 2011 – scenario",
        ),
        (
            2011,
            2012,
            CAT_ID["investing"],
            YOY_2011_TO_2012,
            "Increase in cash used from 2011 to 2012 – scenario",
        ),
    ]
    cur.executemany(
        """INSERT OR IGNORE INTO yoy_changes
               (year_from, year_to, category_id, change_mil, description)
               VALUES (?, ?, ?, ?, ?);""",
        yoy_rows,
    )

    # ------------------------------------------------------------------
    # Distractor data – other categories & random years
    # ------------------------------------------------------------------
    distract_years = list(range(2008, 2013))
    for cat in ["operating", "financing"]:
        for yr in distract_years:
            amt = _rand_amount(100, 4000)
            cur.execute(
                """INSERT OR IGNORE INTO annual_amounts
                       (year, category_id, amount_mil, description)
                       VALUES (?, ?, ?, ?);""",
                (
                    yr,
                    CAT_ID[cat],
                    amt,
                    f"Synthetic placeholder for {cat} cash flow",
                ),
            )

    for cat in ["operating", "financing"]:
        for yr_from in distract_years[:-1]:
            yr_to = yr_from + 1
            change = _rand_amount(-500, 500)
            cur.execute(
                """INSERT OR IGNORE INTO yoy_changes
                       (year_from, year_to, category_id, change_mil, description)
                       VALUES (?, ?, ?, ?, ?);""",
                (
                    yr_from,
                    yr_to,
                    CAT_ID[cat],
                    change,
                    f"Synthetic YoY change for {cat}",
                ),
            )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Create the augmented database file at the given path."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
