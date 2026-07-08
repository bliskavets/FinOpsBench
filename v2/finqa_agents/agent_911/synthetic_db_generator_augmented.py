#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer / noisier SQLite database than the minimal one.  The schema is
purposely more complex so that an agent has to navigate a couple of joins and
filtering steps to reach the correct numbers.

Key design choices for additional complexity
============================================
1.  A separate *metrics* dimension table is introduced so that the metric name
    must be resolved to a `metric_id` before the numeric figures can be pulled.
2.  Year-end balances are stored in *valuation_allowances_yearly* alongside a
    variety of other, irrelevant metrics (quarterly balances, increases,
    reductions, etc.).
3.  A *valuation_allowances_quarterly* table is added which contains quarterly
    data that could easily distract a naïve agent.
4.  A *currency* / *unit* column is present to force the agent (or tools) to
    check the unit of measure.  All relevant records are in millions, but other
    rows might be in thousands.
5.  Additional fiscal years (2014-2020) are generated to increase the size of
    the dataset and the likelihood of spurious matches.

Despite the extra noise, the information required to answer the question is
still present and can be extracted by (metric == 'balance_end' AND unit ==
'million' AND year IN (2016, 2018)).
"""

import argparse
import os
import random
import sqlite3
from datetime import date, timedelta
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def _create_tables(cur: sqlite3.Cursor):
    """Create all tables required for the augmented database."""
    # Dimension table: metric lookup
    cur.execute("DROP TABLE IF EXISTS metrics")
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id      INTEGER PRIMARY KEY,
            metric_name    TEXT UNIQUE NOT NULL,
            description    TEXT
        )
        """
    )

    # Year-level valuation allowances (contains the key figures we care about)
    cur.execute("DROP TABLE IF EXISTS valuation_allowances_yearly")
    cur.execute(
        """
        CREATE TABLE valuation_allowances_yearly (
            year          INTEGER NOT NULL,
            metric_id     INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            unit          TEXT    NOT NULL,  -- "million" / "thousand" / etc.
            notes         TEXT,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        )
        """
    )

    # Quarterly data (pure distraction for this particular task)
    cur.execute("DROP TABLE IF EXISTS valuation_allowances_quarterly")
    cur.execute(
        """
        CREATE TABLE valuation_allowances_quarterly (
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            metric_id     INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            unit          TEXT    NOT NULL,
            PRIMARY KEY (year, quarter, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        )
        """
    )

    # Additional noise: acquisitions table (irrelevant here)
    cur.execute("DROP TABLE IF EXISTS acquisitions")
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acquisition_id INTEGER PRIMARY KEY,
            target_name    TEXT,
            closing_date   TEXT,
            purchase_price REAL
        )
        """
    )


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

METRIC_NAMES: List[Tuple[str, str]] = [
    ("balance_end", "Balance at end of fiscal year (valuation allowance)"),
    ("balance_begin", "Balance at beginning of fiscal year"),
    ("increases", "Annual increases to valuation allowance"),
    ("reductions", "Annual reductions to valuation allowance"),
]


YEARLY_BALANCE_END_DATA = {
    # year: amount in millions
    2014: 150.3,
    2015: 160.7,
    2016: 177.2,  # <- relevant to the question
    2017: 219.1,
    2018: 229.4,  # <- relevant to the question
    2019: 240.8,
    2020: 182.0,  # simulate a drop post-2020 reforms
}


def _populate_metric_dimension(cur: sqlite3.Cursor) -> dict:
    """Insert rows into *metrics* and return a mapping name -> id."""
    name_to_id = {}
    for idx, (metric_name, description) in enumerate(METRIC_NAMES, start=1):
        cur.execute(
            "INSERT INTO metrics (metric_id, metric_name, description) VALUES (?, ?, ?)",
            (idx, metric_name, description),
        )
        name_to_id[metric_name] = idx
    return name_to_id


def _populate_yearly_table(cur: sqlite3.Cursor, name_to_id: dict):
    """Insert yearly data for multiple metrics."""
    # 1) Insert balance_end for real values (unit: million)
    metric_id = name_to_id["balance_end"]
    for year, amount in YEARLY_BALANCE_END_DATA.items():
        cur.execute(
            """
            INSERT INTO valuation_allowances_yearly (year, metric_id, amount, unit)
            VALUES (?, ?, ?, ?)
            """,
            (year, metric_id, amount, "million"),
        )

    # 2) Insert bogus / noise data for other metrics
    random.seed(42)
    for metric_name in ("balance_begin", "increases", "reductions"):
        metric_id = name_to_id[metric_name]
        for year in range(2014, 2021):
            amount = round(random.uniform(10.0, 300.0), 1)
            unit = random.choice(["million", "thousand"])
            cur.execute(
                "INSERT INTO valuation_allowances_yearly (year, metric_id, amount, unit) VALUES (?, ?, ?, ?)",
                (year, metric_id, amount, unit),
            )


def _populate_quarterly_table(cur: sqlite3.Cursor, name_to_id: dict):
    """Generate synthetic quarterly data just to add bulk and potential confusion."""
    random.seed(99)
    for metric_name in METRIC_NAMES:  # iterate over tuple list, not mapping
        metric_id = name_to_id[metric_name[0]]
        for year in range(2014, 2021):
            for q in range(1, 5):
                amount = round(random.uniform(20.0, 70.0), 2)
                cur.execute(
                    "INSERT INTO valuation_allowances_quarterly (year, quarter, metric_id, amount, unit) VALUES (?, ?, ?, ?, ?)",
                    (year, q, metric_id, amount, "million"),
                )


def _populate_acquisitions(cur: sqlite3.Cursor):
    """A handful of rows for the acquisitions table (irrelevant for the answer)."""
    acquisitions = [
        (1, "MPS Packaging", "2017-10-02", 418.0),
        (2, "SP Fiber", "2016-07-15", 286.4),
        (3, "Action Corp", "2019-05-01", 150.0),
    ]
    cur.executemany(
        "INSERT INTO acquisitions (acquisition_id, target_name, closing_date, purchase_price) VALUES (?, ?, ?, ?)",
        acquisitions,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Build (or rebuild) the augmented SQLite database at *db_path*."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    _create_tables(cur)

    # Populate data
    name_to_id = _populate_metric_dimension(cur)
    _populate_yearly_table(cur, name_to_id)
    _populate_quarterly_table(cur, name_to_id)
    _populate_acquisitions(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    # Remove existing DB to ensure a clean rebuild (idempotent behaviour)
    if os.path.exists(args.output):
        os.remove(args.output)

    create_augmented_database(args.output)
    print(f"Augmented synthetic database generated at: {args.output}")


if __name__ == "__main__":
    main()
