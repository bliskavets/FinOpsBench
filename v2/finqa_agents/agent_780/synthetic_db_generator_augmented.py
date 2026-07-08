"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database than the minimal one produced in
`synthetic_db_generator.py`.  The schema is split into multiple tables and a
larger volume of (mostly irrelevant) data is inserted in order to increase the
reasoning difficulty for autonomous agents.

Key design choices for additional complexity
1.  Metric values are no longer stored in a single flat table.  Instead we
    have:
        - metrics               : the canonical list of metric names
        - yearly_metric_values  : the (metric_id, year) ➜ value mapping
2.  The metric required for the task – "interest net of capitalized interest"
    – is *not* stored directly.  Instead, agents must derive it as
        interest_expense(year) - capitalized_interest(year)
    Both component metrics are present in the database.
3.  A variety of extra metrics and years are inserted to act as distractors.
4.  All amounts are stored as INTEGERs representing the value in thousands of
    dollars, matching the units used in the original disclosure.
"""
from __future__ import annotations

import argparse
import os
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

###############################################################################
# Constants & deterministic RNG for reproducibility
###############################################################################

RNG_SEED: int = 42  # So that the generated DB is deterministic across runs
random.seed(RNG_SEED)

DEFAULT_DB_PATH: str = "synthetic_finance.db"

###############################################################################
# Schema helpers
###############################################################################

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Drop existing tables for idempotency / overwrite semantics.
    cur.executescript(
        """
        DROP TABLE IF EXISTS yearly_metric_values;
        DROP TABLE IF EXISTS metrics;

        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT        -- e.g. 'expense', 'revenue', etc.
        );

        CREATE TABLE yearly_metric_values (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            value       INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )
    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

# The metrics we actually care about for the question
CORE_METRICS: List[Tuple[str, str]] = [
    ("interest expense", "expense"),
    ("capitalized interest", "expense"),
]

# Some additional noise metrics
DISTRACTOR_METRICS: List[Tuple[str, str]] = [
    ("total revenue", "revenue"),
    ("operating income", "income"),
    ("research and development expense", "expense"),
    ("general and administrative expense", "expense"),
    ("cash and cash equivalents", "asset"),
]

ALL_METRICS: List[Tuple[str, str]] = CORE_METRICS + DISTRACTOR_METRICS

YEARS: List[int] = list(range(2012, 2019))  # 2012–2018 inclusive

# Ground-truth component values for interest calculations (in thousands)
INTEREST_EXPENSE_K: Dict[int, int] = {
    2014: 207_383,
    2015: 237_088,
    2016: 272_030,
}
CAPITALIZED_INTEREST_K: Dict[int, int] = {
    2014: 10_000,
    2015: 15_000,
    2016: 20_000,
}
# For years outside 2014-2016 we generate plausible but irrelevant numbers

def _rand_positive_value(base: int) -> int:
    """Return a random integer within ±20% of *base* (deterministic RNG)."""
    variance = int(base * 0.2)
    return base + random.randint(-variance, variance)


def _insert_metrics(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert metric names into the *metrics* table and return name➜id map."""
    name_to_id: Dict[str, int] = {}
    for name, category in ALL_METRICS:
        cur.execute(
            "INSERT INTO metrics (name, category) VALUES (?, ?)", (name, category)
        )
        name_to_id[name] = cur.lastrowid
    return name_to_id


def _insert_yearly_values(cur: sqlite3.Cursor, name_to_id: Dict[str, int]) -> None:
    # Populate core metrics with deterministic real / synthetic numbers
    for year in YEARS:
        # interest expense
        if year in INTEREST_EXPENSE_K:
            val = INTEREST_EXPENSE_K[year]
        else:
            val = _rand_positive_value(250_000)
        cur.execute(
            "INSERT INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
            (name_to_id["interest expense"], year, val),
        )

        # capitalized interest
        if year in CAPITALIZED_INTEREST_K:
            val = CAPITALIZED_INTEREST_K[year]
        else:
            val = _rand_positive_value(18_000)
        cur.execute(
            "INSERT INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
            (name_to_id["capitalized interest"], year, val),
        )

    # Populate distractor metrics with random but reasonable values
    for name, _category in DISTRACTOR_METRICS:
        base = 1_000_000 if "revenue" in name else 100_000
        for year in YEARS:
            cur.execute(
                "INSERT INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
                (name_to_id[name], year, _rand_positive_value(base)),
            )


def _populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    name_to_id = _insert_metrics(cur)
    _insert_yearly_values(cur, name_to_id)
    conn.commit()

###############################################################################
# Public build helper
###############################################################################

def build_database(path: str = DEFAULT_DB_PATH) -> None:
    """Build (or overwrite) the SQLite database at *path*."""
    # Ensure parent directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()

###############################################################################
# Entry-point for CLI usage
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance database created at '{args.output}'.")


if __name__ == "__main__":  # pragma: no cover
    main()