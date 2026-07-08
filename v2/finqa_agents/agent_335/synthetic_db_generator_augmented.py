import argparse
import os
import sqlite3
from datetime import datetime
from random import randint, choice, uniform

###############################################################################
# synthetic_db_generator_augmented.py  (Step 5)
###############################################################################
# This script builds a substantially more elaborate SQLite database than the
# minimal version created in Step 2.  The purpose is to introduce additional
# structure, indirection and distractor data while still preserving an
# unambiguous and reachable path to the answer required by the downstream
# tasks.
###############################################################################

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(cur: sqlite3.Cursor):
    """Create multiple tables that together model downgrade collateral data
    plus assorted, task-irrelevant information intended to increase the search
    space for an LLM agent.
    """

    # --- Dimension tables ----------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year            INTEGER PRIMARY KEY,
            reporting_date  TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS downgrade_levels (
            level_id    INTEGER PRIMARY KEY,
            level_name  TEXT UNIQUE NOT NULL,     -- e.g. "one", "two", "three"
            notches     INTEGER NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rating_agencies (
            agency_id   INTEGER PRIMARY KEY,
            agency_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # --- Fact tables ---------------------------------------------------------

    # Holds the amount of collateral/termination payments that would be called
    # after a downgrade of a specific severity for a given year.  Currency is
    # fixed to USD for simplicity but is kept as a column to complicate joins.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateral_payments (
            year         INTEGER NOT NULL,
            level_id     INTEGER NOT NULL,
            agency_id    INTEGER NOT NULL,
            amount_mn    INTEGER NOT NULL,   -- amount in *millions*
            currency     TEXT NOT NULL DEFAULT 'USD',
            note         TEXT,
            PRIMARY KEY (year, level_id, agency_id),
            FOREIGN KEY (year)      REFERENCES years(year),
            FOREIGN KEY (level_id)  REFERENCES downgrade_levels(level_id),
            FOREIGN KEY (agency_id) REFERENCES rating_agencies(agency_id)
        );
        """
    )

    # A completely irrelevant table about cash-flow metrics (distractor).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_metrics (
            year              INTEGER,
            metric_name       TEXT,
            metric_value_bn   REAL,   -- billions
            PRIMARY KEY(year, metric_name)
        );
        """
    )

    # Another distractor: daily liquidity buffer levels.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_liquidity_buffer (
            record_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            business_dt TEXT NOT NULL,
            liquidity_bn REAL NOT NULL
        );
        """
    )


def seed_dimension_tables(cur: sqlite3.Cursor):
    """Populate the dimension tables with deterministic values."""

    # years dim
    years_data = [
        (2011, "2011-12-31"),
        (2012, "2012-12-31"),
        (2013, "2013-12-31"),
        (2014, "2014-12-31"),  # extra year (distractor)
    ]
    cur.executemany("INSERT OR IGNORE INTO years (year, reporting_date) VALUES (?, ?);", years_data)

    # downgrade levels dim
    levels_data = [
        (1, "one", 1, "One-notch downgrade"),
        (2, "two", 2, "Two-notch downgrade"),
        (3, "three", 3, "Three-notch downgrade (noise)"),
        (4, "severe", 4, "Severe multi-notch downgrade (noise)"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO downgrade_levels (level_id, level_name, notches, description) VALUES (?, ?, ?, ?);",
        levels_data,
    )

    # rating agencies dim
    agencies = [
        (1, "Moody's"),
        (2, "S&P"),
        (3, "Fitch"),
    ]
    cur.executemany("INSERT OR IGNORE INTO rating_agencies (agency_id, agency_name) VALUES (?, ?);", agencies)


def seed_collateral_payments(cur: sqlite3.Cursor):
    """Insert both the key values relevant to the answer and a generous amount
    of irrelevant noise rows to increase complexity.
    """

    # Relevant core data (amount_mn is in *millions*) — same across agencies
    core_rows = [
        # (year, level_id, amount)
        (2013, 1,  911),
        (2013, 2, 2989),
        (2012, 1, 1534),
        (2012, 2, 2500),
    ]

    rows_to_insert = []
    for (year, level_id, amount) in core_rows:
        for agency_id in (1, 2, 3):  # store identical values for each agency
            rows_to_insert.append((year, level_id, agency_id, amount, "USD", None))

    # Add distractor rows covering other downgrade levels, years and random
    # amounts, purely to increase the candidate search space for an agent.
    extra_years = [2011, 2014]
    extra_levels = [3, 4]  # 'three', 'severe'
    for year in extra_years:
        for level in extra_levels + [1, 2]:
            for agency_id in (1, 2, 3):
                # generate a random plausible amount between 500 and 6000
                random_amount = randint(500, 6000)
                rows_to_insert.append((year, level, agency_id, random_amount, "USD", "synthetic noise"))

    cur.executemany(
        """
        INSERT OR REPLACE INTO collateral_payments
            (year, level_id, agency_id, amount_mn, currency, note)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        rows_to_insert,
    )


def seed_misc_tables(cur: sqlite3.Cursor):
    """Populate the obviously irrelevant tables used as distractors."""

    # Cash flow metrics (billions)
    metrics = [
        "net_cash_from_operations",
        "net_cash_from_investing",
        "net_cash_from_financing",
        "cash_and_equivalents_ending",
    ]
    for year in (2011, 2012, 2013, 2014):
        for m in metrics:
            cur.execute(
                "INSERT OR REPLACE INTO cash_flow_metrics (year, metric_name, metric_value_bn) VALUES (?, ?, ?);",
                (year, m, round(uniform(-25.0, 25.0), 2)),
            )

    # Daily liquidity buffer (just dump ~30 random rows)
    base_dt = datetime(2013, 12, 1)
    for i in range(30):
        dt = base_dt.replace(day=1 + i)
        cur.execute(
            "INSERT INTO daily_liquidity_buffer (business_dt, liquidity_bn) VALUES (?, ?);",
            (dt.strftime("%Y-%m-%d"), round(uniform(10.0, 120.0), 2)),
        )


def build_database(conn: sqlite3.Connection):
    cur = conn.cursor()

    create_schema(cur)
    seed_dimension_tables(cur)
    seed_collateral_payments(cur)
    seed_misc_tables(cur)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be written (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    # Ensure previous file is removed to avoid leftover state between runs
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        build_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
