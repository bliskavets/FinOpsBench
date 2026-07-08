#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a **richer, harder** SQLite database representing financial metrics for
several companies across multiple years.  The schema is intentionally more
normalized (and therefore requires more joins) than the minimal version created
in *synthetic_db_generator.py*.

Schema (all PRIMARY/FOREIGN-KEY constraints keep the data consistent):

1. companies
   - company_id  INTEGER PRIMARY KEY
   - company_name TEXT UNIQUE NOT NULL

2. metrics
   - metric_id    INTEGER PRIMARY KEY
   - metric_name  TEXT UNIQUE NOT NULL  (e.g. "Gross Margin Percentage")
   - unit         TEXT                  (e.g. "percentage")

3. financial_data
   - company_id   INTEGER  REFERENCES companies(company_id)
   - year         INTEGER
   - metric_id    INTEGER  REFERENCES metrics(metric_id)
   - value        REAL
   - PRIMARY KEY (company_id, year, metric_id)

Only a subset of the rows are relevant for solving the target QA task
("increase in gross-margin percentage 2012 vs 2011 for the target company").
Additional rows for other companies, years, and metrics act as decoys so that
an agent must select the correct path through the tools.
"""

import argparse
import random
import sqlite3
from typing import List, Tuple

# -----------------------------
# Deterministic pseudo-randomness
# -----------------------------
SEED = 42
random.seed(SEED)

# ----------------------------------------------------------------------------
# Helper functions to populate tables with synthetic – yet plausible – figures
# ----------------------------------------------------------------------------

def random_percentage(low: float = 25.0, high: float = 55.0) -> float:
    """Return a random percentage with one decimal place."""
    return round(random.uniform(low, high), 1)


def random_usd(millions_low: int = 10_000, millions_high: int = 200_000) -> float:
    """Return a random USD value (in *millions*) as a float for demonstration."""
    return float(random.randint(millions_low, millions_high))


# ----------------------------------------------------------------------------
# Core DB creation logic
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id    INTEGER PRIMARY KEY,
            company_name  TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id    INTEGER PRIMARY KEY,
            metric_name  TEXT UNIQUE NOT NULL,
            unit         TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_data (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL,
            PRIMARY KEY (company_id, year, metric_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        )
        """
    )

    conn.commit()


def populate_companies(conn: sqlite3.Connection) -> None:
    """Insert three companies (one relevant + two distractors)."""
    companies = [
        (1, "TargetCorp"),   # The company referenced in the scenario
        (2, "RivalInc"),
        (3, "RandomLtd"),
    ]
    conn.executemany("INSERT OR REPLACE INTO companies(company_id, company_name) VALUES (?, ?)", companies)
    conn.commit()


def populate_metrics(conn: sqlite3.Connection) -> None:
    metrics = [
        (1, "Gross Margin Percentage", "percentage"),
        (2, "Net Sales", "USD million"),
        (3, "Operating Income", "USD million"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO metrics(metric_id, metric_name, unit) VALUES (?, ?, ?)", metrics
    )
    conn.commit()


# -----------------------------
# TargetCorp ground-truth values
# -----------------------------
TARGET_GM_DATA: List[Tuple[int, int, int, float]] = [
    # (company_id, year, metric_id, value)
    (1, 2010, 1, 39.4),
    (1, 2011, 1, 40.5),
    (1, 2012, 1, 43.9),
    (1, 2013, 1, 37.0),  # arbitrary extra years (noise)
    (1, 2014, 1, 38.2),
]


def populate_financial_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert the *relevant* TargetCorp rows first
    cur.executemany(
        "INSERT OR REPLACE INTO financial_data(company_id, year, metric_id, value) VALUES (?, ?, ?, ?)",
        TARGET_GM_DATA,
    )

    # Insert randomised decoy rows for other metrics / companies / years
    all_company_ids = [2, 3]  # distractors
    all_years = list(range(2009, 2015))
    metric_ids = [1, 2, 3]

    decoy_rows: List[Tuple[int, int, int, float]] = []
    for cid in all_company_ids:
        for year in all_years:
            for mid in metric_ids:
                # Avoid duplicate rows that might already exist
                if cid == 1 and any((cid, year, mid, _)[:3] == (cid, year, mid) for _ in TARGET_GM_DATA):
                    continue
                if mid == 1:  # Gross-margin percentage
                    value = random_percentage()
                else:
                    value = random_usd()
                decoy_rows.append((cid, year, mid, value))

    # Add some extra noise rows for TargetCorp but different metrics
    for year in all_years:
        # Net Sales
        decoy_rows.append((1, year, 2, random_usd()))
        # Operating Income
        decoy_rows.append((1, year, 3, random_usd(millions_low=1_000, millions_high=10_000)))

    cur.executemany(
        "INSERT OR IGNORE INTO financial_data(company_id, year, metric_id, value) VALUES (?, ?, ?, ?)",
        decoy_rows,
    )

    conn.commit()


# -----------------------------
# Main entry point
# -----------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_companies(conn)
        populate_metrics(conn)
        populate_financial_data(conn)
        print(f"Augmented synthetic DB successfully created at '{args.output}'.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
