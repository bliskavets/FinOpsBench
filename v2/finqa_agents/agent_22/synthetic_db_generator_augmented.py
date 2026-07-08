import argparse
import os
import random
import sqlite3
import sys
from datetime import datetime


"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* synthetic SQLite database than the minimal one
created in step 2.  The goal is to introduce a more realistic, multi-table
schema that stores several financial metrics (only one of which is actually
needed to answer the evaluation question).

Schema Overview
===============
1. years
   - year INTEGER PRIMARY KEY
   - report_date TEXT (ISO string)

2. metrics
   - metric_id INTEGER PRIMARY KEY AUTOINCREMENT
   - metric_name TEXT UNIQUE NOT NULL          -- e.g. "net_derivative_liabilities_under_bilateral_agreements"
   - unit TEXT NOT NULL                        -- always "USD_millions" in this data set

3. metric_values
   - metric_id INTEGER
   - year INTEGER
   - value INTEGER                            -- stored in the unit defined in `metrics.unit`
   - PRIMARY KEY (metric_id, year)
   - FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
   - FOREIGN KEY (year) REFERENCES years(year)

4. downgrade_impact  (pure distraction / noise for the agent)
   - impact_id INTEGER PRIMARY KEY AUTOINCREMENT
   - year INTEGER NOT NULL
   - downgrade_level TEXT CHECK(downgrade_level in ('1-notch','2-notch'))
   - required_collateral INTEGER              -- USD millions
   - FOREIGN KEY(year) REFERENCES years(year)

The *only* values relevant to the answer live in `metric_values` for the
metric named "net_derivative_liabilities_under_bilateral_agreements" and the
years 2013 & 2014.
"""


###############################################################################
# Data used to populate the essential metric (sourced from the scenario)      #
###############################################################################
ESSENTIAL_METRIC_NAME = "net_derivative_liabilities_under_bilateral_agreements"
ESSENTIAL_METRIC_VALUES = {
    2014: 35764,  # USD millions
    2013: 22176,  # USD millions
}

# Populate a handful of *irrelevant* metrics for extra noise.
NOISE_METRICS = {
    "collateral_posted": {2014: 30824, 2013: 18178, 2012: 17000},
    "add_collateral_payment_one_notch": {2014: 1072, 2013: 911},
    "add_collateral_payment_two_notch": {2014: 2815, 2013: 2989},
    "gross_derivative_assets": {2014: 80000, 2013: 74000, 2015: 83000},
}

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # YEARS table
    cur.execute(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY,
            report_date TEXT NOT NULL
        )
        """
    )

    # METRICS reference table
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL
        )
        """
    )

    # FACT table linking metrics to yearly values
    cur.execute(
        """
        CREATE TABLE metric_values (
            metric_id INTEGER,
            year INTEGER,
            value INTEGER,
            PRIMARY KEY(metric_id, year),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(year) REFERENCES years(year)
        )
        """
    )

    # Noise table: downgrade impact
    cur.execute(
        """
        CREATE TABLE downgrade_impact (
            impact_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            downgrade_level TEXT CHECK(downgrade_level in ('1-notch', '2-notch')),
            required_collateral INTEGER,
            FOREIGN KEY(year) REFERENCES years(year)
        )
        """
    )

    conn.commit()


def _populate_years(conn: sqlite3.Connection, all_years):
    cur = conn.cursor()
    for yr in sorted(set(all_years)):
        cur.execute(
            "INSERT INTO years(year, report_date) VALUES (?, ?)",
            (yr, f"{yr}-12-31"),  # assume fiscal year end Dec 31
        )
    conn.commit()


def _populate_metrics_and_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert essential metric
    cur.execute(
        "INSERT INTO metrics(metric_name, unit) VALUES (?, ?)",
        (ESSENTIAL_METRIC_NAME, "USD_millions"),
    )
    essential_metric_id = cur.lastrowid

    # Insert values for essential metric
    for yr, val in ESSENTIAL_METRIC_VALUES.items():
        cur.execute(
            "INSERT INTO metric_values(metric_id, year, value) VALUES (?, ?, ?)",
            (essential_metric_id, yr, val),
        )

    # Insert noise metrics
    for metric_name, yearly_data in NOISE_METRICS.items():
        cur.execute(
            "INSERT INTO metrics(metric_name, unit) VALUES (?, ?)",
            (metric_name, "USD_millions"),
        )
        m_id = cur.lastrowid
        for yr, val in yearly_data.items():
            cur.execute(
                "INSERT INTO metric_values(metric_id, year, value) VALUES (?, ?, ?)",
                (m_id, yr, val),
            )

    conn.commit()


def _populate_downgrade_impact(conn: sqlite3.Connection):
    """Generate some random (irrelevant) downgrade impact rows for flavour."""
    cur = conn.cursor()
    random.seed(42)

    for yr in (2012, 2013, 2014, 2015):
        for level in ("1-notch", "2-notch"):
            required_collateral = random.randint(500, 3500)
            cur.execute(
                "INSERT INTO downgrade_impact(year, downgrade_level, required_collateral) VALUES (?, ?, ?)",
                (yr, level, required_collateral),
            )
    conn.commit()


def create_augmented_database(db_path: str):
    """Create the augmented SQLite database at `db_path`.  If a DB already
    exists at the location, it will be **overwritten**.
    """
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    try:
        # 1. Tables
        _create_tables(conn)

        # Aggregate list of all years appearing in any metric dict
        all_years = set(ESSENTIAL_METRIC_VALUES.keys())
        for _m, yearly_data in NOISE_METRICS.items():
            all_years.update(yearly_data.keys())

        # 2. Populate dimension tables
        _populate_years(conn, all_years)
        _populate_metrics_and_values(conn)

        # 3. Populate noise table
        _populate_downgrade_impact(conn)

    finally:
        conn.close()


###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--db_path",
        "--output",
        dest="db_path",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    try:
        create_augmented_database(args.db_path)
    except Exception as exc:
        print(f"[synthetic_db_generator_augmented] Failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
