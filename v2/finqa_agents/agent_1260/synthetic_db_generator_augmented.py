import argparse
import os
import random
import sqlite3
from datetime import datetime


###############################################################################
# Synthetic Database – Augmented Version                                      #
# --------------------------------------------------------------------------- #
# This script builds a richer schema than the minimal version.  The aim is to #
# increase the complexity of the environment while keeping the information    #
# required to answer the original question intact and discoverable.           #
###############################################################################


# Seed the PRNG so that the data set is deterministic across runs
random.seed(42)


def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create a more elaborate schema including dimension tables and noisy data."""

    # Dimension table holding calendar dates
    cur.execute(
        """
        CREATE TABLE dim_date (
            date_id       INTEGER PRIMARY KEY,
            calendar_date TEXT    NOT NULL, -- ISO date string e.g. '2012-12-31'
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL
        );
        """
    )

    # Measurement types (only one of them is actually needed to answer Q)
    cur.execute(
        """
        CREATE TABLE measurement_type (
            measurement_type_id INTEGER PRIMARY KEY,
            name                TEXT UNIQUE NOT NULL -- e.g. 'DVA_SENSITIVITY_1BP'
        );
        """
    )

    # Fact table storing all numeric measurements
    cur.execute(
        """
        CREATE TABLE dva_measurement_fact (
            date_id            INTEGER NOT NULL,
            measurement_type_id INTEGER NOT NULL,
            value_millions     REAL    NOT NULL,
            FOREIGN KEY(date_id)            REFERENCES dim_date(date_id),
            FOREIGN KEY(measurement_type_id) REFERENCES measurement_type(measurement_type_id)
        );
        """
    )

    # Additional noisy table unrelated to the task (potential distraction)
    cur.execute(
        """
        CREATE TABLE risk_metric (
            metric_id INTEGER PRIMARY KEY,
            metric_name TEXT NOT NULL,
            date_id INTEGER NOT NULL,
            metric_value REAL NOT NULL,
            FOREIGN KEY(date_id) REFERENCES dim_date(date_id)
        );
        """
    )


def _populate_dim_date(cur: sqlite3.Cursor):
    """Insert six end-of-year dates (2009-2014)."""
    date_rows = []
    for y in range(2009, 2015):
        iso_date = f"{y}-12-31"
        dt = datetime.strptime(iso_date, "%Y-%m-%d")
        date_rows.append((y - 2008, iso_date, y, 4))  # date_id = 1,2,...
    cur.executemany(
        "INSERT INTO dim_date (date_id, calendar_date, year, quarter) VALUES (?, ?, ?, ?);",
        date_rows,
    )


def _populate_measurement_type(cur: sqlite3.Cursor):
    """Insert several measurement types (only one is crucial)."""
    types = [
        (1, "DVA_SENSITIVITY_1BP"),  # needed for the task
        (2, "DVA_SENSITIVITY_10BP"),
        (3, "VAR_99_CONF_LEVEL"),
        (4, "STRESS_LOSS_5DAY")
    ]
    cur.executemany(
        "INSERT INTO measurement_type (measurement_type_id, name) VALUES (?, ?);",
        types,
    )


def _populate_dva_measurements(cur: sqlite3.Cursor):
    """Fill the fact table with both relevant and irrelevant data."""

    # True values for the required measurement type (1-bp DVA sensitivity) – in millions
    true_series = {
        2009: 48.0,
        2010: 40.0,
        2011: 35.0,
        2012: 34.0,  # <-- year-over-year change target
        2013: 33.0,
        2014: 36.0,
    }

    records = []
    for year, value in true_series.items():
        date_id = year - 2008  # see _populate_dim_date
        records.append((date_id, 1, value))  # measurement_type_id == 1

    # Add noisy data for the other measurement types (random values)
    for measurement_type_id in (2, 3, 4):
        for year in range(2009, 2015):
            date_id = year - 2008
            noise_val = round(random.uniform(20, 100), 2)
            records.append((date_id, measurement_type_id, noise_val))

    cur.executemany(
        "INSERT INTO dva_measurement_fact (date_id, measurement_type_id, value_millions) VALUES (?, ?, ?);",
        records,
    )


def _populate_risk_metric(cur: sqlite3.Cursor):
    """Generate completely irrelevant risk metrics for extra distraction."""
    metrics = []
    metric_names = ["VaR99", "ExpectedShortfall", "StressLoss"]
    metric_id = 1
    for year in range(2009, 2015):
        date_id = year - 2008
        for m_name in metric_names:
            val = round(random.uniform(100, 500), 1)
            metrics.append((metric_id, m_name, date_id, val))
            metric_id += 1

    cur.executemany(
        "INSERT INTO risk_metric (metric_id, metric_name, date_id, metric_value) VALUES (?, ?, ?, ?);",
        metrics,
    )


def create_augmented_database(db_path: str):
    """Entry-point utility that creates the augmented SQLite DB at *db_path*."""

    # Start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_dim_date(cur)
    _populate_measurement_type(cur)
    _populate_dva_measurements(cur)
    _populate_risk_metric(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the DVA sensitivity task."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database to be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
