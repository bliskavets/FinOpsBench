import argparse
import os
import sqlite3

"""
Synthetic DB Generator for Fleet Composition Scenario (Base Version)
------------------------------------------------------------------
This script creates the minimal SQLite schema required to answer the question:
    "What is the percent of the residential vehicles as part of the fleet?"

Schema
------
Table: fleet_vehicle_info
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    line_of_business   TEXT UNIQUE NOT NULL           -- e.g. residential, commercial, industrial, total
    num_vehicles       INTEGER NOT NULL               -- number of trucks/vehicles in that business line
    average_age_years  REAL                           -- average age in years (kept for completeness)

Only three rows (residential, commercial, industrial) are actually needed for the calculation, but a
"total" row is also inserted to mirror the original disclosure and make downstream tooling simpler.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db  # default path
"""

def create_database(db_path: str) -> None:
    # Remove existing file to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE fleet_vehicle_info (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_of_business TEXT UNIQUE NOT NULL,
            num_vehicles INTEGER NOT NULL,
            average_age_years REAL
        )
        """
    )

    # Insert the data mirroring the values in the original table
    data = [
        ("residential", 7600, 7.0),
        ("commercial", 4300, 7.0),
        ("industrial", 3900, 9.0),
        # The total row can be handy for some tooling; include it for completeness.
        ("total", 15800, 7.5),
    ]

    cur.executemany(
        "INSERT INTO fleet_vehicle_info (line_of_business, num_vehicles, average_age_years) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
