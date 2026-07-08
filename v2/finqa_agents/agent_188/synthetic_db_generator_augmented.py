import argparse
import sqlite3
import os
import random
from pathlib import Path

"""
Synthetic DB Generator (Augmented Version)
-----------------------------------------
This script builds a *richer* SQLite database that makes the path to the
answer less direct.  Instead of keeping the consolidated revenue figures
in a single table, revenues are decomposed into **business segments**.
The consolidated revenue for any year is therefore the *sum* of its
segment-level revenues.

Additional, distracting tables (e.g. operating metrics, currency rates)
are also created so that an agent must pick the correct path in order to
solve the task.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def ensure_parent_dir(path: str):
    parent = Path(path).expanduser().resolve().parent
    parent.mkdir(parents=True, exist_ok=True)


def build_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        -- Primary segment dimension table
        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT     UNIQUE NOT NULL
        );

        -- Revenue recorded at segment granularity
        CREATE TABLE IF NOT EXISTS segment_revenue (
            year         INTEGER,
            segment_id   INTEGER,
            revenue      REAL,
            PRIMARY KEY (year, segment_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        /* Irrelevant but potentially distracting tables */
        CREATE TABLE IF NOT EXISTS operating_metrics (
            year         INTEGER,
            metric_name  TEXT,
            value        REAL,
            PRIMARY KEY (year, metric_name)
        );

        CREATE TABLE IF NOT EXISTS fx_rates (
            date         TEXT,
            currency     TEXT,
            rate_to_usd  REAL,
            PRIMARY KEY (date, currency)
        );
        """
    )


def seed_segments(cur: sqlite3.Cursor):
    segment_names = [
        "Consulting",
        "Outsourcing",
        "Retirement",
        "Compensation",
        # An extra segment not really used in 2009/2010‐totals (noise)
        "Other"
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO segments (name) VALUES (?);",
        [(name,) for name in segment_names],
    )


def get_segment_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT segment_id FROM segments WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{name}' missing from DB")
    return int(row[0])


def seed_revenue(cur: sqlite3.Cursor):
    """Insert segment-level revenue so that totals match the scenario."""
    # Exact breakdowns that add up to the consolidated numbers in the task.
    breakdown_exact = {
        2010: {
            "Consulting": 900.0,
            "Outsourcing": 700.0,
            "Retirement": 311.0,
            "Compensation": 200.0,
            # "Other" intentionally 0 for 2010
        },
        2009: {
            "Consulting": 540.0,
            "Outsourcing": 420.0,
            "Retirement": 167.0,
            "Compensation": 140.0,
        },
        2008: {
            "Consulting": 580.0,
            "Outsourcing": 430.0,
            "Retirement": 196.0,
            "Compensation": 150.0,
        },
    }

    # Insert the exact data first
    for year, segments in breakdown_exact.items():
        for seg_name, revenue in segments.items():
            seg_id = get_segment_id(cur, seg_name)
            cur.execute(
                "INSERT OR REPLACE INTO segment_revenue (year, segment_id, revenue) VALUES (?, ?, ?);",
                (year, seg_id, revenue),
            )

    # Add *distracting / trap* rows for additional years & segments
    random.seed(42)
    extra_years = [2006, 2007, 2011, 2012]
    segment_list = ["Consulting", "Outsourcing", "Retirement", "Compensation", "Other"]
    for year in extra_years:
        for seg_name in segment_list:
            seg_id = get_segment_id(cur, seg_name)
            rand_revenue = round(random.uniform(100.0, 1200.0), 1)
            cur.execute(
                "INSERT OR REPLACE INTO segment_revenue (year, segment_id, revenue) VALUES (?, ?, ?);",
                (year, seg_id, rand_revenue),
            )


def seed_operating_metrics(cur: sqlite3.Cursor):
    metrics = [
        (2010, "operating_income", 234.0),
        (2010, "operating_margin", 11.1),
        (2009, "operating_income", 203.0),
        (2009, "operating_margin", 16.0),
        (2008, "operating_income", 208.0),
        (2008, "operating_margin", 15.3),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO operating_metrics (year, metric_name, value) VALUES (?, ?, ?);",
        metrics,
    )


def seed_fx_rates(cur: sqlite3.Cursor):
    # A couple of irrelevant FX rates
    rates = [
        ("2010-12-31", "EUR", 1.33),
        ("2010-12-31", "GBP", 1.55),
        ("2009-12-31", "EUR", 1.44),
        ("2009-12-31", "GBP", 1.61),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fx_rates (date, currency, rate_to_usd) VALUES (?, ?, ?);",
        rates,
    )


def build_database(db_path: str):
    ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    seed_segments(cur)
    seed_revenue(cur)
    seed_operating_metrics(cur)
    seed_fx_rates(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created/overwritten",
    )
    args = parser.parse_args()

    if os.path.exists(args.output):
        os.remove(args.output)  # start fresh each time

    build_database(args.output)
    print(f"Augmented database created at {args.output}")


if __name__ == "__main__":
    main()
