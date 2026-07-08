import argparse
import os
import random
import sqlite3
from datetime import date
from pathlib import Path

"""
This *augmented* database generator introduces additional tables and many more
rows so that an agent must filter and navigate in order to find the two numbers
that really matter (the 2006 and 2007 net-revenue figures).

Schema overview
---------------
1. fiscal_year
   One row per fiscal year that exists in the synthetic world.

2. financial_metric
   Stores assorted company-level metrics (net revenue, gross revenue, etc.).
   The answer to the downstream question resides in this table: entries where
   name = "net_revenue" for years 2006 and 2007.

3. revenue_component
   Break-out of revenue variances – these rows add noise and are *not* needed
   for the final answer, but they replicate the components listed in the
   narrative (base revenue, volume/weather, …).

4. segment_revenue  (decoy)
   Segment-level revenue by business unit to further increase table/row count.
"""

DB_FILENAME_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or open) the SQLite DB, ensuring its parent directory exists."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            year INTEGER PRIMARY KEY,
            start_date TEXT NOT NULL,
            end_date   TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metric (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER NOT NULL,
            name   TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_year(year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_component (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER NOT NULL,
            component TEXT NOT NULL,
            amount    REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_year(year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_revenue (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL,
            segment    TEXT NOT NULL,
            revenue    REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_year(year)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_fiscal_years(conn: sqlite3.Connection, start: int = 2004, end: int = 2010):
    """Insert fiscal years between *start* and *end* (inclusive)."""
    cur = conn.cursor()
    rows = []
    for yr in range(start, end + 1):
        rows.append(
            (
                yr,
                date(yr, 1, 1).isoformat(),
                date(yr, 12, 31).isoformat(),
            )
        )
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year (year, start_date, end_date) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def insert_financial_metrics(conn: sqlite3.Connection):
    """Populate the financial_metric table with many metrics, including the two we need."""
    cur = conn.cursor()

    metrics = []
    random.seed(42)
    for yr in range(2004, 2011):
        # Add a bunch of irrelevant metrics for noise
        metrics.extend(
            [
                (yr, "gross_revenue", round(random.uniform(800, 1200), 1)),
                (yr, "operating_income", round(random.uniform(100, 300), 1)),
                (yr, "ebitda", round(random.uniform(150, 400), 1)),
            ]
        )

    # NOW insert the *relevant* net_revenue records, carefully matching scenario
    metrics.extend(
        [
            (2006, "net_revenue", 466.1),
            (2007, "net_revenue", 486.9),
        ]
    )

    # Insert some additional net_revenue rows for other years (decoys)
    metrics.extend(
        [
            (2004, "net_revenue", 430.2),
            (2005, "net_revenue", 450.8),
            (2008, "net_revenue", 495.4),
            (2009, "net_revenue", 470.0),
            (2010, "net_revenue", 510.3),
        ]
    )

    cur.executemany(
        "INSERT INTO financial_metric (year, name, amount) VALUES (?, ?, ?);",
        metrics,
    )
    conn.commit()


def insert_revenue_components(conn: sqlite3.Connection):
    cur = conn.cursor()
    components_2007 = [
        (2007, "base_revenue", 7.9),
        (2007, "volume_weather", 4.5),
        (2007, "transmission_revenue", 4.1),
        (2007, "transmission_equalization", 4.0),
        (2007, "reserve_equalization", 3.8),
        (2007, "attala_costs", -10.2),
        (2007, "other", 6.7),
    ]
    # Add the same set for 2006 but shuffle amounts a bit (noise)
    components_2006 = [
        (2006, "base_revenue", 0.0),
        (2006, "volume_weather", 0.0),
        (2006, "transmission_revenue", 0.0),
        (2006, "transmission_equalization", 0.0),
        (2006, "reserve_equalization", 0.0),
        (2006, "attala_costs", 0.0),
        (2006, "other", 0.0),
    ]

    cur.executemany(
        "INSERT INTO revenue_component (year, component, amount) VALUES (?, ?, ?);",
        components_2007 + components_2006,
    )
    conn.commit()


def insert_segment_revenue(conn: sqlite3.Connection):
    cur = conn.cursor()
    segments = ["Residential", "Commercial", "Industrial", "Wholesale", "Transmission"]
    rows = []
    random.seed(99)
    for yr in range(2004, 2011):
        for segment in segments:
            rows.append((yr, segment, round(random.uniform(50, 300), 1)))
    cur.executemany(
        "INSERT INTO segment_revenue (year, segment, revenue) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def generate_database(db_path: str = DB_FILENAME_DEFAULT):
    conn = create_connection(db_path)
    try:
        create_tables(conn)
        insert_fiscal_years(conn)
        insert_financial_metrics(conn)
        insert_revenue_components(conn)
        insert_segment_revenue(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default=DB_FILENAME_DEFAULT,
        help="Output path for the SQLite database.",
    )
    args = parser.parse_args()

    # Recreate from scratch for idempotency in tests
    if os.path.exists(args.output):
        os.remove(args.output)

    generate_database(args.output)
