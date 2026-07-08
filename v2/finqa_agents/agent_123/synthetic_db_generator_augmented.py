import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator
=====================================
This script creates a *richer* SQLite schema than the base environment in
order to lengthen the reasoning path for an agent.  The correct answer is
still present but is now hidden among many irrelevant tables / rows.
"""

# ---------------------------------------------------------------------------
# Global constants & RNG seeding (deterministic)
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema (drops first if exist)."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_financials;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS financial_values;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS years;

        CREATE TABLE years (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE financial_values (
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL    NOT NULL,
            source     TEXT,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );

        CREATE TABLE segments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE segment_financials (
            segment_id INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            revenue    REAL,
            profit     REAL,
            PRIMARY KEY (segment_id, year_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id)    REFERENCES years(id)
        );
        """
    )

# ---------------------------------------------------------------------------
# Data-population helpers
# ---------------------------------------------------------------------------

def _populate_reference_tables(cur: sqlite3.Cursor) -> None:
    """Insert static reference data for *years*, *metrics* and *segments*."""

    # Years – include noise years before and after target
    years = [2011, 2012, 2013, 2014, 2015, 2016]
    cur.executemany("INSERT INTO years (fiscal_year) VALUES (?);", [(y,) for y in years])

    # Metric catalogue – include many irrelevant metrics
    metric_names = [
        ("operating_income", "Operating income (millions)"),
        ("revenue", "Total revenue (millions)"),
        ("gross_profit", "Gross profit (millions)"),
        ("net_income", "Net income (millions)"),
        ("ebitda", "Earnings before interest, taxes, depreciation and amortisation"),
        ("operating_margin", "Operating margin (%)"),
    ]
    cur.executemany("INSERT INTO metrics (name, description) VALUES (?, ?);", metric_names)

    # Segments – pure noise for this task
    segments = ["Risk Solutions", "HR Solutions", "Consulting", "Corporate"]
    cur.executemany("INSERT INTO segments (segment_name) VALUES (?);", [(s,) for s in segments])


def _metric_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (name,))
    result = cur.fetchone()
    if result is None:
        raise ValueError(f"Metric '{name}' not found – schema population bug.")
    return result[0]


def _year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM years WHERE fiscal_year = ?;", (year,))
    result = cur.fetchone()
    if result is None:
        raise ValueError(f"Year '{year}' not found – schema population bug.")
    return result[0]


def _populate_financial_values(cur: sqlite3.Cursor) -> None:
    """Insert both relevant and distracting rows into *financial_values*."""

    # 1️⃣  Core datapoints required for the answer
    datapoints = [
        (2013, "operating_income", 1540.0, "10-K extracted"),
        (2014, "operating_income", 1648.0, "10-K extracted"),
    ]

    # 2️⃣  Add irrelevant years for the same metric
    for yr in [2011, 2012, 2015, 2016]:
        value = random.uniform(1200.0, 2000.0)
        datapoints.append((yr, "operating_income", round(value, 2), "synthetic"))

    # 3️⃣  Add plenty of irrelevant metrics across all years
    other_metrics = ["revenue", "gross_profit", "net_income", "ebitda", "operating_margin"]
    for yr in [2011, 2012, 2013, 2014, 2015, 2016]:
        for metric in other_metrics:
            if metric == "operating_margin":
                val = random.uniform(10.0, 30.0)  # percentage values
            else:
                val = random.uniform(7000.0, 9000.0)
            datapoints.append((yr, metric, round(val, 2), "synthetic"))

    # Bulk insert – convert fiscal_year & metric name to their surrogate keys
    rows = [
        (_year_id(cur, yr), _metric_id(cur, met), val, src)
        for (yr, met, val, src) in datapoints
    ]

    cur.executemany(
        "INSERT INTO financial_values (year_id, metric_id, value, source) VALUES (?, ?, ?, ?);",
        rows,
    )


def _populate_segment_financials(cur: sqlite3.Cursor) -> None:
    """Insert segment-level noisy data (not needed for the task)."""

    cur.execute("SELECT id FROM segments;")
    segment_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM years;")
    year_ids = [row[0] for row in cur.fetchall()]

    payload = []
    for seg_id in segment_ids:
        for yr_id in year_ids:
            revenue = random.uniform(500.0, 3000.0)
            profit = random.uniform(50.0, 400.0)
            payload.append((seg_id, yr_id, round(revenue, 2), round(profit, 2)))

    cur.executemany(
        "INSERT INTO segment_financials (segment_id, year_id, revenue, profit) VALUES (?, ?, ?, ?);",
        payload,
    )

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str = DEFAULT_DB_PATH) -> None:
    """Generate the augmented SQLite DB at *db_path*."""

    # Ensure parent directory exists (important when path contains folders)
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_reference_tables(cur)
    _populate_financial_values(cur)
    _populate_segment_financials(cur)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
