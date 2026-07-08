import argparse
import os
import sqlite3
import random


def generate_facility_name(region_prefix: str, idx: int) -> str:
    """Generate a deterministic (yet somewhat realistic) facility name."""
    return f"{region_prefix.upper()}_PLANT_{idx:02d}"


def create_database(db_path: str):
    # Remove the database file if it already exists to allow re-generation
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Table that lists every manufacturing facility
    cur.execute(
        """
        CREATE TABLE facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            region TEXT NOT NULL
        );
        """
    )

    # Region-level counts taken from the scenario table
    region_counts = {
        "EU": 13,
        "EEMA": 9,
        "ASIA": 13,
        "LATIN_AMERICA_CANADA": 11,
    }

    # Insert a row per facility; names are deterministic but varied
    for region, count in region_counts.items():
        for idx in range(1, count + 1):
            name = generate_facility_name(region, idx)
            cur.execute(
                "INSERT INTO facilities (name, region) VALUES (?, ?);",
                (name, region),
            )

    # 2. Optional helper table that stores pre-aggregated region totals
    cur.execute(
        """
        CREATE TABLE region_facility_totals (
            region TEXT PRIMARY KEY,
            facility_count INTEGER NOT NULL
        );
        """
    )
    for region, count in region_counts.items():
        cur.execute(
            "INSERT INTO region_facility_totals (region, facility_count) VALUES (?, ?);",
            (region, count),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be generated.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
