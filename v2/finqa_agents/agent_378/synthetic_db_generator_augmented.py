import argparse
import os
import sqlite3
from random import uniform, choice, randint, random

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a *richer* SQLite database than the minimal version that
was produced in step-2.  The goal of the augmented DB is to keep the
information required to answer the target question while embedding it in a
larger schema with additional – mostly distracting – data so that automated
reasoning agents have to traverse a slightly longer path.

Schema Overview
===============
1. metrics
   • metric_id   INTEGER  PK
   • metric_name TEXT     (e.g.  "coupon")
   • category    TEXT     (e.g.  "borrowing_cost")

2. yearly_metric_values
   • year        INTEGER
   • metric_id   INTEGER   FK→metrics(metric_id)
   • value       REAL      (percentage value)
   • PRIMARY KEY (year, metric_id)

3. rate_adjustments
   • year             INTEGER
   • adjustment_type  TEXT     (e.g.  "rate_reduction_swaps")
   • value            REAL     (delta in percentage-points; negative ⇒ rate decreases)
   • notes            TEXT
   • PRIMARY KEY (year, adjustment_type)

4. unrelated_economic_data   (pure noise)
   • id    INTEGER PK
   • year  INTEGER
   • series_name TEXT
   • figure REAL

The *effective* borrowing rate after swaps can be derived as:
    effective_rate = coupon + rate_reduction_swaps
because the adjustment values are stored as signed deltas.

For 2015 specifically we store:
    coupon                     = 4.0
    rate_reduction_swaps       = -1.9
which yields an effective rate of 2.1 and therefore a difference of 1.9 ppts.

We additionally load several irrelevant records so that the DB looks
realistic and is not trivially searchable.
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT    NOT NULL,
            category    TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_metric_values (
            year      INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );

        CREATE TABLE IF NOT EXISTS rate_adjustments (
            year             INTEGER NOT NULL,
            adjustment_type  TEXT    NOT NULL,
            value            REAL    NOT NULL,
            notes            TEXT,
            PRIMARY KEY (year, adjustment_type)
        );

        CREATE TABLE IF NOT EXISTS unrelated_economic_data (
            id          INTEGER PRIMARY KEY,
            year        INTEGER,
            series_name TEXT,
            figure      REAL
        );
        """
    )
    conn.commit()


def insert_core_finance_data(conn: sqlite3.Connection):
    """Insert the metrics and the values genuinely needed to solve the task."""
    cur = conn.cursor()

    # 1️⃣  Load metrics table
    metrics = [
        (1, "coupon", "borrowing_cost"),
        # We *deliberately* do NOT store a row for "effective_after_swaps" to force
        # agents to derive it via the adjustment table.
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics(metric_id, metric_name, category) VALUES (?,?,?);",
        metrics,
    )

    # 2️⃣  Yearly coupon values (realistic numbers from disclosure)
    yearly_vals = [
        (2015, 1, 4.0),  # coupon 2015
        (2014, 1, 4.2),
        (2013, 1, 4.4),
        # Add some distractor years
        (2012, 1, 4.6),
        (2011, 1, 4.8),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO yearly_metric_values(year, metric_id, value) VALUES (?,?,?);",
        yearly_vals,
    )

    # 3️⃣  Rate adjustments capturing the impact of swaps (negative values ↓ rate)
    adjustments = [
        (2015, "rate_reduction_swaps", -1.9, "LIBOR-indexed pay-float receive-fixed"),
        (2014, "rate_reduction_swaps", -1.9, "Continuation of 2012 swap programme"),
        (2013, "rate_reduction_swaps", -2.2, "Swaps tied to 3-month USD LIBOR"),
        # Noise adjustment rows
        (2015, "currency_basis", 0.1, "USD/EUR basis impact"),
        (2015, "other_hedges", -0.05, "Credit spread hedges"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO rate_adjustments(year, adjustment_type, value, notes) VALUES (?,?,?,?);",
        adjustments,
    )
    conn.commit()


def insert_noise(conn: sqlite3.Connection, start_year: int = 2005, end_year: int = 2020):
    """Populate the unrelated_economic_data table with random numbers to make the
    DB more cluttered. This data is *never* used for the answer.
    """
    cur = conn.cursor()
    noise_rows = []
    series_options = [
        "GDP_growth", "inflation", "consumer_sentiment", "unemployment_rate", "housing_index"
    ]
    record_id = 1
    for yr in range(start_year, end_year + 1):
        for _ in range(randint(3, 7)):
            noise_rows.append(
                (record_id, yr, choice(series_options), round(uniform(-5, 8), 2))
            )
            record_id += 1
    cur.executemany(
        "INSERT INTO unrelated_economic_data(id, year, series_name, figure) VALUES (?,?,?,?);",
        noise_rows,
    )
    conn.commit()


def main(db_path: str):
    # Ensure repeatable runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_core_finance_data(conn)
        insert_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Where the SQLite DB will be written"
    )
    args = parser.parse_args()
    main(args.output)
