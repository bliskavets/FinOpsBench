import argparse
import os
import sqlite3
from pathlib import Path
from random import randint, uniform, choice

"""Synthetic DB Generator – Augmented version
This version decomposes the simple single-table structure used previously into a
more realistic multi-table relational schema.  Figures needed to answer the
question are now buried inside a generic metrics table with many additional
irrelevant rows that serve as distractors.  The schema is kept small enough to
run quickly yet complex enough to require joins and proper filtering.
"""

###############################################################################
# Configuration helpers                                                       #
###############################################################################

DEFAULT_DB_PATH = "synthetic_finance.db"


###############################################################################
# Data generation                                                             #
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented synthetic finance database."""

    # Regions table (dimension)
    cur.execute(
        """
        CREATE TABLE regions (
            region_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    # Facilities table (dimension)
    cur.execute(
        """
        CREATE TABLE facilities (
            facility_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT NOT NULL,
            region_id     INTEGER,
            commission_year INTEGER,
            decommission_year INTEGER,
            FOREIGN KEY (region_id) REFERENCES regions (region_id)
        );
        """
    )

    # Generic financial / operational metrics table (fact)
    cur.execute(
        """
        CREATE TABLE facility_metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,   -- e.g. carrying_value, impairment_expense, operating_income
            value_million REAL NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities (facility_id)
        );
        """
    )

    # Indexes to speed up look-ups by facility + year + metric
    cur.execute("CREATE INDEX idx_metrics_facility_year ON facility_metrics(facility_id, fiscal_year);")
    cur.execute("CREATE INDEX idx_metrics_name ON facility_metrics(metric_name);")


def seed_reference_data(cur: sqlite3.Cursor):
    """Insert the core reference data rows (regions + facilities)."""

    # 1) Regions
    regions = [
        "North America",
        "Europe",
        "Asia",
        "South America",
        "Africa",
    ]
    cur.executemany("INSERT INTO regions(name) VALUES (?);", [(r,) for r in regions])

    # Helper to fetch region_id quickly
    cur.execute("SELECT region_id, name FROM regions;")
    region_lookup = {name: rid for rid, name in cur.fetchall()}

    # 2) Facilities (a truthful one plus distractors)
    facilities = [
        # name, region, commission_year, decommission_year
        ("Huntington Beach Generating Station", "North America", 1958, None),
        ("Tisza II Plant", "Europe", 1985, None),
        ("Deepwater Power Plant", "North America", 1990, 2011),
        ("Kelanitissa BOT Facility", "Asia", 2002, None),
        ("Marcona Wind Farm", "South America", 2014, None),  # unrelated
        ("Morupule B", "Africa", 2012, None),               # unrelated
    ]

    cur.executemany(
        """
        INSERT INTO facilities(facility_name, region_id, commission_year, decommission_year)
        VALUES (?,?,?,?);
        """,
        [
            (name, region_lookup[reg], com_year, decom_year)
            for name, reg, com_year, decom_year in facilities
        ],
    )


def seed_metrics(cur: sqlite3.Cursor):
    """Insert financial / operational metrics for each facility."""

    # Map facility name -> id for convenience
    cur.execute("SELECT facility_id, facility_name FROM facilities;")
    fac_lookup = {name: fid for fid, name in cur.fetchall()}

    # Truthful figures for Huntington Beach (needed for answer)
    truthful_rows = [
        (fac_lookup["Huntington Beach Generating Station"], 2010, "carrying_value", 288.0),
        (fac_lookup["Huntington Beach Generating Station"], 2010, "impairment_expense", 200.0),
    ]

    # Additional accurate figures for other facilities (distractors but internally consistent)
    distraction_core = [
        ("Tisza II Plant", 2010, "carrying_value", 160.0),
        ("Tisza II Plant", 2010, "impairment_expense", 85.0),
        ("Deepwater Power Plant", 2010, "carrying_value", 300.0),
        ("Deepwater Power Plant", 2010, "impairment_expense", 79.0),
        ("Kelanitissa BOT Facility", 2010, "carrying_value", 66.0),
        ("Kelanitissa BOT Facility", 2010, "impairment_expense", 24.0),
    ]

    distraction_rows = [
        (fac_lookup[name], year, metric, val)
        for name, year, metric, val in distraction_core
    ]

    # Generate a wealth of random, irrelevant metrics for multiple years and metrics
    random_metric_names = [
        "maintenance_cost",
        "operating_income",
        "fuel_cost",
        "capacity_factor",
        "expected_life_extension_cost",
        "greenhouse_gas_emissions",
    ]

    random_rows = []
    for fid in fac_lookup.values():
        for year in range(2008, 2015):
            # Every facility every year gets 3 random metrics, values randomised.
            for _ in range(3):
                metric = choice(random_metric_names)
                # Avoid overlap with key metrics for 2010
                if (fid == fac_lookup["Huntington Beach Generating Station"] and year == 2010 and metric in ("carrying_value", "impairment_expense")):
                    continue
                val = round(uniform(10, 500), 2)
                random_rows.append((fid, year, metric, val))

    # Insert all
    cur.executemany(
        """
        INSERT INTO facility_metrics(facility_id, fiscal_year, metric_name, value_million)
        VALUES (?,?,?,?);
        """,
        truthful_rows + distraction_rows + random_rows,
    )


def populate_database(db_path: str):
    # Remove existing DB to ensure idempotency (helpful in iterative runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema
    create_schema(cur)

    # 2. Seed reference and fact tables
    seed_reference_data(cur)
    seed_metrics(cur)

    conn.commit()
    conn.close()


###############################################################################
# Main CLI                                                                    #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to SQLite DB output file.")
    args = parser.parse_args()

    populate_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
