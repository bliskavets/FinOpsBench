import argparse
import sqlite3
import os
import random

"""
This script builds a **minimal** synthetic sqlite database that contains all the
information required to answer the question:
    "what is the approximately number of vehicles that were converted to compressed natural gas"

The database contains two tables:
1. fleet_by_business  – the breakdown of the company fleet by line-of-business
2. fleet_metrics      – assorted company-wide fleet metrics (only one of them –
                        the share of CNG vehicles – is relevant for the answer)

Both tables are sufficient (but not more) for later tools to calculate the
number of CNG-powered vehicles.

NOTE:  We purposefully limit ourselves to an essential schema at this stage
because in the *augmented* version we will enrich it with more distracting data.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table 1: fleet_by_business – information reproduced from the disclosure table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_by_business (
            business_unit      TEXT PRIMARY KEY,
            vehicle_count      INTEGER NOT NULL,
            average_age_years  REAL    NOT NULL
        );
        """
    )

    # Table 2: fleet_metrics – key/value style table for overall metrics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_metrics (
            metric      TEXT PRIMARY KEY,
            value_num   REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data exactly reflects the disclosure
    fleet_rows = [
        ("residential",      7200, 7.5),
        ("small-container", 4600, 7.1),
        ("large-container", 4100, 8.8),
        ("total",          15900, 7.7)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fleet_by_business (business_unit, vehicle_count, average_age_years) VALUES (?,?,?);",
        fleet_rows
    )

    # Store the percentage of the fleet that operates on natural gas.
    # We keep the same number that appears in the narrative (19%).
    cur.execute(
        "INSERT OR REPLACE INTO fleet_metrics (metric, value_num) VALUES (?, ?);",
        ("cng_share_percent", 19.0)
    )

    # --- OPTIONAL noise (can help later with traps) --------------------------
    # Insert some additional metrics that are **not** needed to answer the
    # question but make the schema look more realistic.
    extra_metrics = [
        ("automated_route_share_percent", 75.0),
        ("replacement_purchase_cng_percent_2017", 30.0),
        ("cng_fueling_stations", 37.0)
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO fleet_metrics (metric, value_num) VALUES (?, ?);",
        extra_metrics
    )

    conn.commit()


def build_database(path: str):
    # Remove existing db so script is idempotent
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the fleet scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to save the sqlite database")
    args = parser.parse_args()

    build_database(args.output)
    # Provide a tiny success message so that running the script manually gives feedback.
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
