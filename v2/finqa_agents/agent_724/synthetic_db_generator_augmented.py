import argparse
import os
import sqlite3
from typing import List

"""
synthetic_db_generator_augmented.py
----------------------------------
This is the *augmented* (hard-mode) version of the tiny fleet database that was
created in the earlier phase of the exercise.  The goal here is to enrich the
schema with additional – mostly irrelevant – data and to split the information
that *is* relevant across several tables so that an agent has to traverse a
longer reasoning chain.

The correct answer («3021») must still be derivable, yet it should *not* be
accessible through a single obvious query.

Schema-at-a-glance (only the columns that matter for the task are described):

1. business_units
   └─ id INTEGER PK
   └─ name TEXT UNIQUE (e.g. “residential”, …)

2. fleet_inventory
   └─ year INTEGER    – calendar year of the snapshot
   └─ business_id INT – FK → business_units.id
   └─ vehicle_count INT
   └─ avg_age REAL
   PK (year, business_id)

3. fleet_fuel_mix
   └─ year INTEGER
   └─ fuel_type TEXT   – e.g. “Diesel”, “CNG”, …
   └─ share_percent REAL   – percentage of TOTAL fleet (NOT of a business unit)
   PK (year, fuel_type)

4. misc_metrics   ← a place for lots of distracting stuff

Design choices that make the environment more challenging:
•  Data are provided for three separate years (2016-2018); only 2017 matters.
•  The absolute TOTAL fleet size is **not** stored explicitly.  It has to be
   reconstructed by summing the vehicle counts of all business units for the
   relevant year.
•  The percentage of CNG share is stored (19%).  Multiplying the two numbers is
   the only way to obtain the answer.
•  Several additional fuels are present as red herrings (Diesel, Gasoline,
   Electric).
•  Dozens of extra metrics are inserted into ‘misc_metrics’ so that an agent
   cannot simply scan the schema for an obviously named column.
"""

YEARS: List[int] = [2016, 2017, 2018]
BUSINESS_UNITS = [
    (1, "residential"),
    (2, "small-container"),
    (3, "large-container"),
]
FUEL_TYPES = ["Diesel", "CNG", "Gasoline", "Electric"]

# The authoritative disclosure numbers for 2017 (everything else is noise)
TRUE_FLEET_2017 = {
    "residential": 7200,
    "small-container": 4600,
    "large-container": 4100,
}
TRUE_CNG_SHARE_2017 = 19.0  # percent


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _reset_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE business_units (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fleet_inventory (
            year           INTEGER NOT NULL,
            business_id    INTEGER NOT NULL,
            vehicle_count  INTEGER NOT NULL,
            avg_age_years  REAL NOT NULL,
            PRIMARY KEY (year, business_id),
            FOREIGN KEY (business_id) REFERENCES business_units(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fleet_fuel_mix (
            year          INTEGER NOT NULL,
            fuel_type     TEXT    NOT NULL,
            share_percent REAL    NOT NULL,
            PRIMARY KEY (year, fuel_type)
        );
        """
    )

    # bucket for tons of irrelevant stuff
    cur.execute(
        """
        CREATE TABLE misc_metrics (
            year   INTEGER,
            metric TEXT,
            value  REAL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    conn.commit()


def _populate_business_units(cur: sqlite3.Cursor):
    cur.executemany(
        "INSERT INTO business_units (id, name) VALUES (?, ?);",
        BUSINESS_UNITS,
    )


def _populate_fleet_inventory(cur: sqlite3.Cursor):
    import random, math

    for yr in YEARS:
        for bid, bname in BUSINESS_UNITS:
            if yr == 2017:
                # use the true disclosure numbers
                vcount = TRUE_FLEET_2017[bname]
            else:
                # fabricate some plausible noise (±5%)
                base = TRUE_FLEET_2017[bname]
                vcount = int(round(base * random.uniform(0.95, 1.05)))
            avg_age = round(random.uniform(6.5, 9.0), 1)
            cur.execute(
                "INSERT INTO fleet_inventory (year, business_id, vehicle_count, avg_age_years) "
                "VALUES (?, ?, ?, ?);",
                (yr, bid, vcount, avg_age),
            )


def _populate_fuel_mix(cur: sqlite3.Cursor):
    import random

    for yr in YEARS:
        if yr == 2017:
            shares = {
                "CNG": TRUE_CNG_SHARE_2017,
                "Diesel": 69.0,  # 100-19-12 = 69 (leave 12% for gasoline+electric)
                "Gasoline": 11.5,
                "Electric": 0.5,
            }
        else:
            # random believable mixes that still sum to ~100
            cng = random.uniform(15.0, 18.5)
            diesel = random.uniform(70.0, 75.0 - cng)
            gasoline = random.uniform(5.0, 10.0)
            electric = max(0.1, 100.0 - (cng + diesel + gasoline))
            shares = {
                "CNG": round(cng, 1),
                "Diesel": round(diesel, 1),
                "Gasoline": round(gasoline, 1),
                "Electric": round(electric, 1),
            }
        # write to DB
        for fuel, pct in shares.items():
            cur.execute(
                "INSERT INTO fleet_fuel_mix (year, fuel_type, share_percent) VALUES (?, ?, ?);",
                (yr, fuel, pct),
            )


def _populate_misc_metrics(cur: sqlite3.Cursor):
    import random

    bogus_metrics = [
        "operating_margin", "route_automation_share", "recycling_rate",
        "employee_turnover", "avg_driver_hours", "fleet_capex_usd_mn",
        "cng_fueling_stations", "maintenance_cost_per_vehicle",
    ]
    for yr in YEARS:
        for metric in bogus_metrics:
            cur.execute(
                "INSERT INTO misc_metrics (year, metric, value) VALUES (?, ?, ?);",
                (yr, metric, random.uniform(1.0, 100.0)),
            )


# ---------------------------------------------------------------------------
# public API (script entry-point)
# ---------------------------------------------------------------------------

def build_database(path: str):
    _reset_db(path)
    conn = sqlite3.connect(path)
    try:
        _create_schema(conn)
        cur = conn.cursor()
        _populate_business_units(cur)
        _populate_fleet_inventory(cur)
        _populate_fuel_mix(cur)
        _populate_misc_metrics(cur)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite path")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()
