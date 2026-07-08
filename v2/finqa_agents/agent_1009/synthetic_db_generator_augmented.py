import argparse
import os
import sqlite3
from random import Random

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script creates a *richer* SQLite database than the minimal version used
in step-2.  The numbers required to answer the task (AFS investment securities
– average & period-end for 2017) are still present, but the data are now split
across multiple tables and supplemented with a variety of distracting
financial information so that an agent must pick the correct path.

Schema overview
===============
1. investment_balances_average
   • year INTEGER
   • category TEXT  – e.g., "AFS", "HTM", "TRADING"
   • avg_balance REAL  – average balance during the year (in millions)

2. investment_balances_period_end
   • year INTEGER
   • category TEXT  – same domain as above
   • ending_balance REAL – period-end balance (in millions)

3. interest_rate_curves          (noise table)
4. derivative_exposures          (noise table)
5. macroeconomic_scenarios       (noise table)

Only (1) and (2) are useful to compute the required ratio, but the extra
objects increase the search space and simulate a more realistic financial
warehouse.
"""

###############################################################################
#  Helpers
###############################################################################

def _maybe_remove(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        -- Average balances for different investment categories
        CREATE TABLE investment_balances_average (
            year          INTEGER NOT NULL,
            category      TEXT    NOT NULL,
            avg_balance   REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );

        -- Period-end balances for investment categories
        CREATE TABLE investment_balances_period_end (
            year            INTEGER NOT NULL,
            category        TEXT    NOT NULL,
            ending_balance  REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );

        -- Below are *noise* tables only.
        CREATE TABLE interest_rate_curves (
            curve_date  TEXT  NOT NULL,
            tenor       TEXT  NOT NULL,
            rate        REAL  NOT NULL,
            PRIMARY KEY (curve_date, tenor)
        );

        CREATE TABLE derivative_exposures (
            trade_id      TEXT PRIMARY KEY,
            counterparty  TEXT,
            notional      REAL,
            mtm           REAL
        );

        CREATE TABLE macroeconomic_scenarios (
            scenario_id  TEXT PRIMARY KEY,
            description  TEXT,
            gdp_growth   REAL,
            unemployment REAL,
            cpi          REAL
        );
        """
    )


def _populate_core_tables(cur: sqlite3.Cursor):
    # Data drawn from the original scenario (in millions)
    avg_data = [
        (2015, "AFS", 264758),
        (2016, "AFS", 226892),
        (2017, "AFS", 219345),
        # Add unrelated categories for extra complexity
        (2015, "HTM", 50044),
        (2016, "HTM", 51358),
        (2017, "HTM", 47927),
        (2017, "TRADING", 123456),  # noise
    ]

    period_end_data = [
        (2015, "AFS", 238704),
        (2016, "AFS", 236670),
        (2017, "AFS", 200247),
        (2015, "HTM", 49073),
        (2016, "HTM", 50168),
        (2017, "HTM", 47733),
        (2017, "TRADING", 130000),  # noise
    ]

    cur.executemany(
        "INSERT INTO investment_balances_average (year, category, avg_balance) VALUES (?,?,?);",
        avg_data,
    )

    cur.executemany(
        "INSERT INTO investment_balances_period_end (year, category, ending_balance) VALUES (?,?,?);",
        period_end_data,
    )


def _populate_noise_tables(cur: sqlite3.Cursor):
    rnd = Random(42)

    # Populate interest_rate_curves with some deterministic pseudo-random data
    curve_dates = ["2015-12-31", "2016-12-31", "2017-12-31"]
    tenors = ["1M", "3M", "6M", "1Y", "2Y", "5Y", "10Y"]
    rows = []
    for d in curve_dates:
        for t in tenors:
            rate = round(rnd.uniform(0.5, 4.0), 3)
            rows.append((d, t, rate))
    cur.executemany(
        "INSERT INTO interest_rate_curves (curve_date, tenor, rate) VALUES (?,?,?);",
        rows,
    )

    # Derivative exposures – 50 fake trades
    trades = []
    for i in range(50):
        trade_id = f"IRSWAP_{i:03d}"
        counterparty = f"CP_{rnd.randint(1,20):02d}"
        notional = rnd.randint(10_000, 500_000)
        mtm = rnd.uniform(-5_000, 5_000)
        trades.append((trade_id, counterparty, notional, round(mtm, 2)))
    cur.executemany(
        "INSERT INTO derivative_exposures (trade_id, counterparty, notional, mtm) VALUES (?,?,?,?);",
        trades,
    )

    # Macroeconomic scenarios
    scenarios = [
        ("BASE", "Baseline projection", 2.0, 4.1, 2.2),
        ("ADVERSE", "Severe global recession", -3.5, 9.5, -0.5),
        ("STRESSED", "Moderate stress", 0.5, 6.3, 1.0),
    ]
    cur.executemany(
        "INSERT INTO macroeconomic_scenarios (scenario_id, description, gdp_growth, unemployment, cpi) VALUES (?,?,?,?,?);",
        scenarios,
    )


def build_augmented_database(db_path: str):
    _maybe_remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_core_tables(cur)
    _populate_noise_tables(cur)

    conn.commit()
    conn.close()

###############################################################################
#  Entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
