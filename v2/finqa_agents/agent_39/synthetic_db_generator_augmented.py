import argparse
import os
import sqlite3
from random import randint, choice, uniform

""" 
Augmented Synthetic DB Generator
--------------------------------
This generator creates a richer schema than the minimal one used earlier.  
The target information (goodwill balances for 2015 & 2016) is no longer
stored directly.  Instead it must be derived from opening-of-year balances
plus several individual adjustment rows spread across a second table.  
Additional, irrelevant metrics are inserted to increase the search space.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def create_schema(cur: sqlite3.Cursor):
    # Metric catalogue – one row per high-level financial metric
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        );
        """
    )

    # Opening (beginning-of-year) balances for every metric & fiscal year
    cur.execute(
        """
        CREATE TABLE metric_opening_balance (
            metric_id   INTEGER,
            fiscal_year INTEGER,
            opening_balance INTEGER,          -- stored in whole dollars
            PRIMARY KEY (metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Individual in-year adjustments (positive or negative) that reconcile
    # the opening balance to the closing balance.
    cur.execute(
        """
        CREATE TABLE metric_adjustments (
            adjustment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id     INTEGER,
            fiscal_year   INTEGER,
            adj_type      TEXT,
            amount        INTEGER,      -- positive or negative whole dollars
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )


def seed_data(cur: sqlite3.Cursor):
    """Insert both relevant and distracting data rows."""

    # ------------- Metric catalogue -------------
    metrics = [
        (1, "goodwill"),
        (2, "intangible_assets"),
        (3, "property_plant_equipment"),
        (4, "other_noncurrent_assets"),  # purely distracting
    ]
    cur.executemany("INSERT INTO metrics(metric_id, name) VALUES(?, ?);", metrics)

    # -------- Opening balances (relevant & noise) --------
    opening_rows = [
        # goodwill (relevant)
        (1, 2014, 1642438),
        (1, 2015, 1642438),   # balance at beginning of fiscal-2015
        (1, 2016, 1636526),   # balance at beginning of fiscal-2016
        # intangible assets (noise)
        (2, 2014, 550000),
        (2, 2015, 530000),
        (2, 2016, 525000),
        # property plant & equipment (noise)
        (3, 2014, 1800000),
        (3, 2015, 1750000),
        (3, 2016, 1700000),
    ]
    cur.executemany(
        "INSERT INTO metric_opening_balance(metric_id, fiscal_year, opening_balance) VALUES(?, ?, ?);",
        opening_rows,
    )

    # -------- Adjustment rows --------
    goodwill_adjustments = [
        # year 2015 (reconcile to 1,636,526)
        (1, 2015, "acquisition_finalisation",   -1105),
        (1, 2015, "other_acquisition_adj",       3663),
        (1, 2015, "fx_translation",            -8470),
        # year 2016 (reconcile to 1,679,116)
        (1, 2016, "other_acquisition_adj",      44046),
        (1, 2016, "fx_translation",             -1456),
    ]

    # fabricate lots of irrelevant adjustment data to make exploration harder
    noise_adjustments = []
    for year in (2014, 2015, 2016):
        for metric_id in (2, 3, 4):
            for _ in range(randint(2, 5)):
                noise_adjustments.append(
                    (
                        metric_id,
                        year,
                        choice(["revaluation", "impairment", "fx_translation", "acquisition", "disposal"]),
                        int(uniform(-20000, 20000)),
                    )
                )

    cur.executemany(
        "INSERT INTO metric_adjustments(metric_id, fiscal_year, adj_type, amount) VALUES(?, ?, ?, ?);",
        goodwill_adjustments + noise_adjustments,
    )


# -----------------------------------------------------------------------------
# ENTRY POINT
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Create an augmented synthetic finance sqlite database for the goodwill % change question.",
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Where the sqlite database should be written (default synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Make generator idempotent – destroy any pre-existing DB at same path
    if os.path.exists(args.output):
        os.remove(args.output)

    with sqlite3.connect(args.output) as conn:
        cur = conn.cursor()
        create_schema(cur)
        seed_data(cur)
        conn.commit()


if __name__ == "__main__":
    main()
