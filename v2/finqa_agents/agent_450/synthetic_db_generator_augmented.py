import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* synthetic SQLite database than the minimal one
created earlier.  The goal is to introduce extra structure and noise so that
an agent must follow a slightly longer reasoning chain (through the
appropriate tools) to obtain the correct figures.

Schema (high-level):

1. years
   ├─ year_id INTEGER PRIMARY KEY
   └─ fiscal_year INTEGER UNIQUE NOT NULL            -- e.g. 2018

2. derivative_metrics
   ├─ metric_id INTEGER PRIMARY KEY
   ├─ year_id  INTEGER  NOT NULL REFERENCES years(year_id)
   ├─ metric_name TEXT   NOT NULL                    -- e.g. 'fair_value_receivables'
   └─ value_billion REAL NOT NULL                    -- value in USD billions

3. business_segments (distractor table)
   ├─ segment_id INTEGER PRIMARY KEY
   └─ segment_name TEXT NOT NULL                     -- e.g. 'Asset Management'

4. segment_financials (distractor table)
   ├─ fin_id INTEGER PRIMARY KEY
   ├─ segment_id INTEGER NOT NULL REFERENCES business_segments(segment_id)
   ├─ year_id   INTEGER NOT NULL REFERENCES years(year_id)
   ├─ metric_name TEXT  NOT NULL                     -- e.g. 'revenue'
   └─ amount_billion REAL NOT NULL

Only a subset of rows are actually relevant to the downstream question, but
many additional rows/metrics/years are inserted to make the DB less
trivial.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table of fiscal years
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # Core table with derivative-related metrics (includes our FV numbers)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_metrics (
            metric_id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value_billion REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );
        """
    )

    # Distractor tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS business_segments (
            segment_id INTEGER PRIMARY KEY,
            segment_name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            fin_id INTEGER PRIMARY KEY,
            segment_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            amount_billion REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES business_segments(segment_id),
            FOREIGN KEY (year_id)   REFERENCES years(year_id)
        );
        """
    )

    conn.commit()


def populate_years(conn: sqlite3.Connection):
    cur = conn.cursor()
    years_to_insert = [2016, 2017, 2018, 2019, 2020]  # a bit of history & future

    cur.executemany(
        "INSERT OR IGNORE INTO years (fiscal_year) VALUES (?);",
        [(y,) for y in years_to_insert],
    )
    conn.commit()


def fetch_year_id(conn: sqlite3.Connection, fiscal_year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM years WHERE fiscal_year = ?;", (fiscal_year,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Year {fiscal_year} was not inserted in years table.")
    return int(res[0])


def populate_derivative_metrics(conn: sqlite3.Connection):
    """Insert both relevant and irrelevant derivative metrics."""
    cur = conn.cursor()

    # Relevant metric name constant
    FV_METRIC = "fair_value_receivables"

    # Mapping of fiscal_year -> fair value number
    fv_data = {
        2016: random.uniform(50, 60),  # synthetic numbers for noise
        2017: 56.5,                    # from scenario
        2018: 54.2,                    # from scenario
        2019: random.uniform(50, 60),
        2020: random.uniform(50, 60),
    }

    rows = []
    for year, fv in fv_data.items():
        year_id = fetch_year_id(conn, year)
        rows.append((year_id, FV_METRIC, fv))

        # For complexity: insert some *other* derivative metrics per year
        for other_metric in [
            "gross_notional",
            "collateral_posted",
            "peak_exposure",
            "average_exposure",
        ]:
            rows.append(
                (
                    year_id,
                    other_metric,
                    random.uniform(10, 100),  # irrelevant synthetic value
                )
            )

    cur.executemany(
        """
        INSERT INTO derivative_metrics (year_id, metric_name, value_billion)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_distractor_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    segments = [
        "Consumer Banking",
        "Corporate & Investment Banking",
        "Commercial Banking",
        "Asset Management",
    ]

    cur.executemany(
        "INSERT INTO business_segments (segment_name) VALUES (?);",
        [(s,) for s in segments],
    )

    # Link random segment financials for several years & random metrics
    metrics = ["revenue", "net_income", "assets", "roe"]
    for segment_id in range(1, len(segments) + 1):
        for fiscal_year in [2016, 2017, 2018, 2019, 2020]:
            year_id = fetch_year_id(conn, fiscal_year)
            for metric in metrics:
                amt = random.uniform(5, 40)
                cur.execute(
                    """
                    INSERT INTO segment_financials
                        (segment_id, year_id, metric_name, amount_billion)
                    VALUES (?, ?, ?, ?);
                    """,
                    (segment_id, year_id, metric, amt),
                )
    conn.commit()


# ---------------------------------------------------------------------------
# main execution
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (harder version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_years(conn)
        populate_derivative_metrics(conn)
        populate_distractor_tables(conn)

    print(f"Augmented synthetic DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
