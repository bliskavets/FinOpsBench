import argparse
import os
import random
import sqlite3
from datetime import datetime


def generate_augmented_db(db_path: str):
    """Create a more sophisticated SQLite database that models facilities square-footage
    across multiple years, regions and facility ownership types.  The schema is built
    so that answering the *owned-as-a-percentage-of-total in the United States for
    2016* question requires joining several tables and isolating the right *year*.

    Schema
    ======
    1. regions
       id            INTEGER PRIMARY KEY
       name          TEXT UNIQUE             e.g. "United States", "Germany"
       region_group  TEXT                    e.g. "North America", "Europe"

    2. facility_types
       id            INTEGER PRIMARY KEY
       type_name     TEXT UNIQUE             e.g. "owned", "leased", "total"
       ownership     TEXT                    Sometimes duplicates *type_name* but gives
                                             another dimension (e.g. "in-use", "reserve")

    3. facilities_metrics
       id                  INTEGER PRIMARY KEY
       region_id           INTEGER  REFERENCES regions(id)
       facility_type_id    INTEGER  REFERENCES facility_types(id)
       year                INTEGER  -- calendar year of measurement
       square_feet_mn      REAL     -- square feet in *millions*

    Several additional distraction tables are also created (business_units,
    capex_forecast) that are *not* needed to answer the target question, but will
    appear in the DB to increase its complexity.
    """

    # ------------------------------------------------------------------
    #  Remove any pre-existing DB so the script is idempotent
    # ------------------------------------------------------------------
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    #  Core tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            region_group TEXT NOT NULL
        );

        CREATE TABLE facility_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name TEXT UNIQUE NOT NULL,
            ownership TEXT NOT NULL
        );

        CREATE TABLE facilities_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL,
            facility_type_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            square_feet_mn REAL NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(id),
            FOREIGN KEY(facility_type_id) REFERENCES facility_types(id)
        );
        """
    )

    # ------------------------------------------------------------------
    #  Distraction tables (never used by the solver but present)
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name TEXT UNIQUE NOT NULL,
            headcount INTEGER NOT NULL
        );

        CREATE TABLE capex_forecast (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            capex_musd REAL NOT NULL,
            FOREIGN KEY(unit_id) REFERENCES business_units(id)
        );
        """
    )

    # ------------------------------------------------------------------
    #  Populate dictionary tables
    # ------------------------------------------------------------------
    regions = [
        ("United States", "North America"),
        ("Canada", "North America"),
        ("Mexico", "North America"),
        ("Germany", "Europe"),
        ("France", "Europe"),
        ("China", "Asia"),
        ("Japan", "Asia"),
        ("Brazil", "South America"),
    ]
    cur.executemany("INSERT INTO regions (name, region_group) VALUES (?, ?);", regions)

    facility_types = [
        ("owned", "in-use"),
        ("leased", "in-use"),
        ("total", "calculated"),  # total = owned + leased
        ("reserve", "on-hold"),     # distraction value
    ]
    cur.executemany("INSERT INTO facility_types (type_name, ownership) VALUES (?, ?);", facility_types)

    # Helper maps for convenience
    cur.execute("SELECT id, name FROM regions;")
    region_id_of = {name: rid for rid, name in cur.fetchall()}
    cur.execute("SELECT id, type_name FROM facility_types;")
    type_id_of = {name: tid for tid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    #  Populate facilities_metrics
    # ------------------------------------------------------------------
    random.seed(42)  # ensure deterministic dummy data

    years = list(range(2014, 2020))  # 2014-2019 inclusive

    # Function to create synthetic base numbers for noise rows
    def rand_sqft(base):
        return round(random.uniform(base * 0.6, base * 1.4), 1)

    rows = []

    # Populate with random data for every combination (except we will override
    # United States 2016 for the target rows with the *true* scenario values).
    for region in region_id_of.keys():
        for year in years:
            # Random baseline owned & leased
            owned_val = rand_sqft(30)  # millions sq ft
            leased_val = rand_sqft(5)
            total_val = round(owned_val + leased_val, 1)

            rows.extend([
                (region_id_of[region], type_id_of["owned"], year, owned_val),
                (region_id_of[region], type_id_of["leased"], year, leased_val),
                (region_id_of[region], type_id_of["total"], year, total_val),
            ])

            # sometimes add reserve rows to confuse things
            if random.random() < 0.3:
                reserve_val = rand_sqft(10)
                rows.append((region_id_of[region], type_id_of["reserve"], year, reserve_val))

    # ------------------------------------------------------------------
    #  Inject the *true* numbers for United States, year 2016
    # ------------------------------------------------------------------
    target_year = 2016
    us_rid = region_id_of["United States"]
    rows.extend([
        (us_rid, type_id_of["owned"], target_year, 31.5),
        (us_rid, type_id_of["leased"], target_year, 2.5),
        (us_rid, type_id_of["total"], target_year, 34.0),
    ])

    # Commit the metrics data
    cur.executemany(
        """
        INSERT INTO facilities_metrics (region_id, facility_type_id, year, square_feet_mn)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # ------------------------------------------------------------------
    #  Populate distraction tables with nonsense data
    # ------------------------------------------------------------------
    units = [
        ("Logic Products", 1200),
        ("Memory Products", 950),
        ("IoT Division", 400),
    ]
    cur.executemany("INSERT INTO business_units (unit_name, headcount) VALUES (?, ?);", units)

    cur.execute("SELECT id FROM business_units;")
    unit_ids = [uid for (uid,) in cur.fetchall()]

    for uid in unit_ids:
        for y in years:
            capex = round(random.uniform(50, 500), 2)
            cur.execute(
                "INSERT INTO capex_forecast (unit_id, year, capex_musd) VALUES (?, ?, ?);",
                (uid, y, capex),
            )

    # Finalize
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator for facility space scenario (complex version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
