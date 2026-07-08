import argparse
import sqlite3

"""Synthetic database generator for the Fleet CNG calculation scenario.
This script creates a SQLite database that contains only the information
necessary to answer the question:
    "What is the approximate number of vehicles in the fleet that are operating on compressed natural gas (CNG)?"

Two tables are created:
1. fleet_category_summary  - holds vehicle counts per business line as well as the total.
2. fleet_conversion_stats - holds percentage statistics about the fleet (e.g., share operating on CNG).

These tables purposefully mirror only the essential pieces of information found in the source
scenario so that tool abstractions can later query them.
"""

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table with number of vehicles per category. One of the rows is the 'total' row.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_category_summary (
            category TEXT PRIMARY KEY,
            vehicle_count INTEGER NOT NULL,
            average_age INTEGER
        )
        """
    )

    # Table with various fleet‐wide statistics (currently only the CNG percentage is required).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_conversion_stats (
            stat_name TEXT PRIMARY KEY,
            stat_value REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert rows corresponding to the scenario's table.
    category_rows = [
        ("residential", 7600, 7),
        ("commercial", 4300, 6),
        ("industrial", 3600, 9),
        ("total", 15500, 7),  # total row we will use
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fleet_category_summary (category, vehicle_count, average_age) VALUES (?, ?, ?)",
        category_rows,
    )

    # Insert the statistic that 12% of the fleet operates on natural gas.
    stat_rows = [
        ("cng_percentage", 12.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fleet_conversion_stats (stat_name, stat_value) VALUES (?, ?)",
        stat_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for fleet CNG scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
