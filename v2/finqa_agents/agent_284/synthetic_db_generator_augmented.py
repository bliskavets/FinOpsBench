import argparse
import os
import random
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ----------------------------------------------------------------------------
# Synthetic, MORE-COMPLEX schema than the minimal version.
# ----------------------------------------------------------------------------
# We normalise the data into three tables to increase indirection:
#   1. years              – list of fiscal years.
#   2. financial_metrics  – list of metric names (e.g. fair_value_per_share).
#   3. metric_values      – junction table (year_id, metric_id, value).
# This requires two hops (year → id, metric → id, then junction) to obtain the
# desired value, adding complexity for tool-builders / agents.
# ----------------------------------------------------------------------------

YEARS = list(range(2010, 2016))  # a few extra, distracting years

FINANCIAL_METRICS = [
    "fair_value_per_share",
    "average_risk_free_interest_rate",
    "expected_volatility",
    "expected_life_years",
    # Irrelevant / noisy metrics to mislead naïve agents
    "total_employee_count",
    "dummy_metric_alpha",
]

# Ground-truth numeric data for the metrics relevant to the task.
GROUND_TRUTH_VALUES = {
    # metric_name : { year : value }
    "fair_value_per_share": {
        2011: 22.78,
        2012: 23.93,
        2013: 19.47,
    },
    "average_risk_free_interest_rate": {
        2011: 1.7,
        2012: 0.7,
        2013: 0.8,
    },
    "expected_volatility": {
        2011: 27.0,
        2012: 31.0,
        2013: 31.0,
    },
    "expected_life_years": {
        2011: 4.5,
        2012: 4.6,
        2013: 4.6,
    },
}

# For the remaining metrics / years not explicitly defined above we generate
# pseudo-random placeholder numbers so that simple pattern-matching strategies
# become brittle.
RANDOM_SEED = 42
random.seed(RANDOM_SEED)


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. years
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY
        );
        """
    )

    # 2. financial_metrics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # 3. metric_values (many-to-many)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            year_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(metric_id)
        );
        """
    )

    conn.commit()


def populate_years(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO years (year_id) VALUES (?);", [(y,) for y in YEARS])
    conn.commit()


def populate_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO financial_metrics (name) VALUES (?);",
        [(m,) for m in FINANCIAL_METRICS],
    )
    conn.commit()


def populate_metric_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Retrieve IDs to avoid extra queries later
    metric_ids = {
        name: mid
        for (mid, name) in cur.execute("SELECT metric_id, name FROM financial_metrics;")
    }

    # Insert ground-truth values first
    rows = []
    for metric_name, year_vals in GROUND_TRUTH_VALUES.items():
        for year, val in year_vals.items():
            rows.append((year, metric_ids[metric_name], val))

    # Generate pseudo-random noise for undefined cells
    for metric in FINANCIAL_METRICS:
        for year in YEARS:
            key_defined = metric in GROUND_TRUTH_VALUES and year in GROUND_TRUTH_VALUES[metric]
            if key_defined:
                continue  # already inserted a ground-truth row
            # Random float with 2 decimal places between sensible ranges
            noise_val = round(random.uniform(1.0, 100.0), 2)
            rows.append((year, metric_ids[metric], noise_val))

    cur.executemany(
        "INSERT OR REPLACE INTO metric_values (year_id, metric_id, value) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def generate_db(db_path: str = DEFAULT_DB_PATH):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_years(conn)
        populate_metrics(conn)
        populate_metric_values(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with multi-table schema.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()
