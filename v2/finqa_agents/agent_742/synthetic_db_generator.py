import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
This script creates a local SQLite database that models the fleet information
needed to answer the financial-domain question:
    "What is the ratio of the number of vehicles for the residential line of business to large-container?"

Schema (minimal for the current task):
    Table: fleet_statistics
        line_of_business      TEXT PRIMARY KEY
        number_of_vehicles    INTEGER NOT NULL
        average_vehicle_age   REAL

Only the data that are necessary to compute the ratio are inserted, but we keep
all rows from the original excerpt to make the table look realistic.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_statistics (
            line_of_business TEXT PRIMARY KEY,
            number_of_vehicles INTEGER NOT NULL,
            average_vehicle_age REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("residential", 7000, 7.5),
        ("small-container", 4700, 7.0),
        ("large-container", 4300, 8.8),
        ("total", 16000, 7.7),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO fleet_statistics
        (line_of_business, number_of_vehicles, average_vehicle_age)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for fleet statistics.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
