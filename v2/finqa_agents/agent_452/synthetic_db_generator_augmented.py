import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

"""
This *augmented* database generator introduces a more granular and relational
schema compared with the initial one-table design.  The core figures are split
across multiple tables (reporting_periods, award_categories, award_metrics),
with additional unrelated rows to create potential distraction for an agent.

Key facts required to derive the answer (period 2017-12-31 / RSU_NONVESTED):
    • metric = "total_unrecognized_comp_cost"  →  value = 6.0 (million USD)
    • metric = "remaining_life_years"          →  value = 1.5 (years)
The rest of the data are decoys.
"""

def create_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # master table of reporting periods (e.g., year-ends, quarter-ends)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_periods (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_end_date TEXT    NOT NULL UNIQUE            -- ISO date
        );
        """
    )

    # different award types / logical groupings
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS award_categories (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name   TEXT NOT NULL UNIQUE              -- e.g., RSU_NONVESTED
        );
        """
    )

    # granular metrics per award & period
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS award_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL REFERENCES reporting_periods(id) ON DELETE CASCADE,
            category_id     INTEGER NOT NULL REFERENCES award_categories(id) ON DELETE CASCADE,
            metric_name     TEXT    NOT NULL,                 -- e.g., total_unrecognized_comp_cost
            metric_value    REAL    NOT NULL,                 -- numeric value
            unit            TEXT    NOT NULL,                 -- e.g., million_USD / years
            UNIQUE(period_id, category_id, metric_name)
        );
        """
    )

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, column: str, value: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    # insert if not exists
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (value,))
    return cur.lastrowid


def seed_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Ensure idempotency – wipe prior data
    cur.execute("DELETE FROM award_metrics;")
    cur.execute("DELETE FROM award_categories;")
    cur.execute("DELETE FROM reporting_periods;")

    # --- Insert reporting periods ---
    periods = [
        "2017-12-31",
        "2016-12-31",
        "2015-12-31",
        "2018-03-31",  # decoy quarter
    ]
    period_ids = {d: _get_id(cur, "reporting_periods", "period_end_date", d) for d in periods}

    # --- Insert award categories ---
    categories = [
        "RSU_NONVESTED",          # the one we care about
        "STOCK_OPTIONS",
        "PSU_PERFORMANCE",
    ]
    category_ids = {c: _get_id(cur, "award_categories", "category_name", c) for c in categories}

    # --- Core metrics for the answer (RSU_NONVESTED, 2017-12-31) ---
    essential_metrics = [
        (
            period_ids["2017-12-31"],
            category_ids["RSU_NONVESTED"],
            "total_unrecognized_comp_cost",
            6.0,
            "million_USD",
        ),
        (
            period_ids["2017-12-31"],
            category_ids["RSU_NONVESTED"],
            "remaining_life_years",
            1.5,
            "years",
        ),
    ]

    # --- Add decoy metrics (other categories / other periods) ---
    decoys = [
        # Prior year RSU data
        (period_ids["2016-12-31"], category_ids["RSU_NONVESTED"], "total_unrecognized_comp_cost", 5.0, "million_USD"),
        (period_ids["2016-12-31"], category_ids["RSU_NONVESTED"], "remaining_life_years", 2.0, "years"),
        # Stock options metrics (irrelevant)
        (period_ids["2017-12-31"], category_ids["STOCK_OPTIONS"], "total_unrecognized_comp_cost", 3.2, "million_USD"),
        (period_ids["2017-12-31"], category_ids["STOCK_OPTIONS"], "remaining_life_years", 2.8, "years"),
        # Performance share units metrics (irrelevant)
        (period_ids["2015-12-31"], category_ids["PSU_PERFORMANCE"], "total_unrecognized_comp_cost", 7.1, "million_USD"),
        (period_ids["2015-12-31"], category_ids["PSU_PERFORMANCE"], "remaining_life_years", 3.1, "years"),
        # Random quarter values
        (period_ids["2018-03-31"], category_ids["RSU_NONVESTED"], "total_unrecognized_comp_cost", 4.8, "million_USD"),
        (period_ids["2018-03-31"], category_ids["RSU_NONVESTED"], "remaining_life_years", 1.2, "years"),
    ]

    cur.executemany(
        """
        INSERT INTO award_metrics (period_id, category_id, metric_name, metric_value, unit)
        VALUES (?, ?, ?, ?, ?)
        """,
        essential_metrics + decoys,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite database for the RSU scenario.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        seed_core_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
