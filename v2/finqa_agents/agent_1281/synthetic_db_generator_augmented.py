#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

An *augmented* version of the synthetic-database generator that produces a far
richer (and noisier) schema than the minimal database created in
`synthetic_db_generator.py`.  The intent is to make the environment more
challenging for agentic models while still preserving a clean multi-hop path to
answer the original question:

    "What was the change in millions of total trade receivables net from 2015 to 2016?"

Key design choices to increase complexity:

1.  **Schema Normalisation** – The core fact (metric value per year) is now split
    across three tables: `metrics`, `metric_synonyms`, and `metric_values`.
2.  **Distractor Data** – Dozens of extra metrics, years, and synonyms are
    inserted that are irrelevant for the required computation, providing
    tempting but useless paths for an agent that does not reason carefully.
3.  **Synonym Indirection** – Agents can no longer rely on an exact text match;
    they need to resolve from a user-facing name (or a synonym) to its internal
    `metric_id` before retrieving numeric values.

Regardless of the extra noise, the *only* correct path to the answer still goes
through the `total trade receivables net` metric for fiscal years 2015 and 2016.

Usage:
-------
    python synthetic_db_generator_augmented.py --output synthetic_finance.db

The generated SQLite database *overwrites* any existing file at the target path.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
# SCHEMA DEFINITIONS
###############################################################################

SCHEMA_STATEMENTS: str = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS metrics (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT UNIQUE NOT NULL,
    category TEXT,
    unit     TEXT DEFAULT 'millions'
);

CREATE TABLE IF NOT EXISTS metric_synonyms (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id  INTEGER NOT NULL,
    synonym    TEXT NOT NULL,
    FOREIGN KEY(metric_id) REFERENCES metrics(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS metric_values (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id     INTEGER NOT NULL,
    fiscal_year   INTEGER NOT NULL,
    amount_value  REAL    NOT NULL,
    FOREIGN KEY(metric_id) REFERENCES metrics(id) ON DELETE CASCADE,
    UNIQUE(metric_id, fiscal_year)
);
"""

###############################################################################
# SYNTHETIC CONTENT
###############################################################################

# 1. Canonical metric names we care about as well as distractors
METRICS: List[Tuple[str, str]] = [
    ("total trade receivables net", "working capital"),
    ("total trade receivables gross", "working capital"),
    ("revenue", "income statement"),
    ("net income", "income statement"),
    ("operating cash flow", "cash flow statement"),
    ("capital expenditures", "cash flow statement"),
    # Additional distractors
    ("total assets", "balance sheet"),
    ("total liabilities", "balance sheet"),
    ("shareholders equity", "balance sheet"),
]

# 2. Synonyms for metrics (focus on the key metric + some for distractors)
SYNONYMS: Dict[str, List[str]] = {
    "total trade receivables net": [
        "Total Receivables Net",
        "Trade Receivables Net",
        "Net Trade Receivables",
    ],
    "revenue": ["Sales", "Top Line"],
    "net income": ["Profit", "Bottom Line"],
}

# 3. Metric values per year.  We include a wide range of fiscal years so that
#    filtering by 2015/2016 is required.
#    The *only* truth-critical numbers are for "total trade receivables net" in
#    2015 and 2016 (1731 and 1639 respectively).  Everything else is made-up
#    but plausible.
VALUES_TEMPLATE: Dict[str, Dict[int, float]] = {
    "total trade receivables net": {
        2013: 1500.0,
        2014: 1590.0,
        2015: 1731.0,  # <- prior year
        2016: 1639.0,  # <- current year
        2017: 1655.0,
        2018: 1702.0,
    },
    "total trade receivables gross": {
        yr: val + 50 for yr, val in {
            2013: 1500.0,
            2014: 1590.0,
            2015: 1731.0,
            2016: 1639.0,
            2017: 1655.0,
            2018: 1702.0,
        }.items()
    },
    "revenue": {
        2013: 5700,
        2014: 6000,
        2015: 6400,
        2016: 7000,
        2017: 7450,
        2018: 7900,
    },
    "net income": {
        2013: 700,
        2014: 750,
        2015: 810,
        2016: 860,
        2017: 890,
        2018: 950,
    },
    "operating cash flow": {
        2013: 1000,
        2014: 1100,
        2015: 1120,
        2016: 1200,
        2017: 1280,
        2018: 1350,
    },
    "capital expenditures": {
        2013: 300,
        2014: 320,
        2015: 350,
        2016: 370,
        2017: 390,
        2018: 410,
    },
    "total assets": {yr: 10000 + (yr - 2013) * 500 for yr in range(2013, 2019)},
    "total liabilities": {yr: 6000 + (yr - 2013) * 300 for yr in range(2013, 2019)},
    "shareholders equity": {yr: 4000 + (yr - 2013) * 200 for yr in range(2013, 2019)},
}

###############################################################################
# DATABASE GENERATION LOGIC
###############################################################################

def generate_database(db_path: str) -> None:
    """(Re)create the SQLite database populated with augmented synthetic data."""

    # Ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove existing file to start fresh (idempotency)
    if os.path.isfile(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_STATEMENTS)
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Insert metrics
        # ------------------------------------------------------------------
        metric_id_map: Dict[str, int] = {}
        for name, category in METRICS:
            cur.execute(
                "INSERT INTO metrics (name, category) VALUES (?, ?)", (name, category)
            )
            metric_id = cur.lastrowid
            metric_id_map[name] = metric_id

        # ------------------------------------------------------------------
        # Insert synonyms (if any)
        # ------------------------------------------------------------------
        for canonical_name, syn_list in SYNONYMS.items():
            metric_id = metric_id_map[canonical_name]
            for syn in syn_list:
                cur.execute(
                    "INSERT INTO metric_synonyms (metric_id, synonym) VALUES (?, ?)",
                    (metric_id, syn),
                )

        # ------------------------------------------------------------------
        # Insert metric values for all configured years
        # ------------------------------------------------------------------
        for metric_name, yearly_map in VALUES_TEMPLATE.items():
            metric_id = metric_id_map[metric_name]
            for year, amount in yearly_map.items():
                cur.execute(
                    "INSERT INTO metric_values (metric_id, fiscal_year, amount_value) VALUES (?, ?, ?)",
                    (metric_id, year, amount),
                )

        conn.commit()

    print(f"Augmented synthetic database successfully written to '{db_path}'.")

###############################################################################
# ENTRY POINT
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
