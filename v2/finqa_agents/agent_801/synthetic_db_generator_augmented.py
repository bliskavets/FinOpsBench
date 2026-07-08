import argparse
import os
import sqlite3
from datetime import date, timedelta
import random

"""
Augmented Synthetic DB Generator
--------------------------------
This generator creates a *richer* SQLite schema than the one used in the
minimal environment.  The goal is to preserve the data necessary to answer
our target question while surrounding it with additional structure and
noise that make the environment more challenging for an autonomous agent.

Schema Overview
===============
1. locations
   id           INTEGER  PK
   city         TEXT
   state        TEXT
   country      TEXT (default "USA")

2. facilities
   id           INTEGER  PK
   location_id  INTEGER  FK -> locations(id)
   facility_tag TEXT      -- e.g. "primary", "backup", etc.  (noise)

3. measurements
   id              INTEGER  PK
   facility_id     INTEGER  FK -> facilities(id)
   measurement_type TEXT     -- e.g. "net_sqft", "gross_sqft", "employee_cnt"
   value           REAL
   as_of_date      TEXT      -- ISO (YYYY-MM-DD)
   unit            TEXT      -- e.g. "sqft", "people"

Only *one* specific row is ultimately necessary to answer the question for
**each** of the two facilities in question:
   (facility_id_of_alpharetta, "net_sqft", 260000, "2015-12-31", "sqft")
   (facility_id_of_jersey,     "net_sqft", 109000, "2015-12-31", "sqft")

Everything else is designed to act as distractors.
"""

def reset_db(db_path: str):
    """Delete the database file if present so generation is idempotent."""
    if os.path.exists(db_path):
        os.remove(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE locations (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            city     TEXT NOT NULL,
            state    TEXT NOT NULL,
            country  TEXT NOT NULL DEFAULT 'USA'
        );

        CREATE TABLE facilities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id   INTEGER NOT NULL,
            facility_tag  TEXT DEFAULT 'primary',
            FOREIGN KEY(location_id) REFERENCES locations(id)
        );

        CREATE TABLE measurements (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id      INTEGER NOT NULL,
            measurement_type TEXT NOT NULL,
            value            REAL NOT NULL,
            as_of_date       TEXT NOT NULL,
            unit             TEXT NOT NULL,
            FOREIGN KEY(facility_id) REFERENCES facilities(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Helper utilities to populate data
# ---------------------------------------------------------------------------

def add_location(cur, city: str, state: str, country: str = "USA") -> int:
    cur.execute(
        "INSERT INTO locations (city, state, country) VALUES (?, ?, ?);",
        (city.lower(), state.lower(), country.upper()),
    )
    return cur.lastrowid


def add_facility(cur, location_id: int, tag: str = "primary") -> int:
    cur.execute(
        "INSERT INTO facilities (location_id, facility_tag) VALUES (?, ?);",
        (location_id, tag),
    )
    return cur.lastrowid


def add_measurement(cur, facility_id: int, m_type: str, value: float, as_of: str, unit: str):
    cur.execute(
        """
        INSERT INTO measurements (facility_id, measurement_type, value, as_of_date, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        (facility_id, m_type, value, as_of, unit),
    )


# ---------------------------------------------------------------------------
# Populate the DB with both signal and a lot of noise
# ---------------------------------------------------------------------------

def populate_core_data(conn: sqlite3.Connection):
    """Insert the critical rows required for answering the question."""
    cur = conn.cursor()

    # Critical locations
    alpharetta_loc = add_location(cur, "alpharetta", "georgia")
    jersey_loc = add_location(cur, "jersey city", "new jersey")

    # Facilities (one each)
    alpharetta_fac = add_facility(cur, alpharetta_loc, tag="primary")
    jersey_fac = add_facility(cur, jersey_loc, tag="primary")

    # Required net square footage measurements for 2015-12-31
    add_measurement(cur, alpharetta_fac, "net_sqft", 260000, "2015-12-31", "sqft")
    add_measurement(cur, jersey_fac, "net_sqft", 109000, "2015-12-31", "sqft")

    # Also add their gross measurements to confuse things
    add_measurement(cur, alpharetta_fac, "gross_sqft", 300000, "2015-12-31", "sqft")
    add_measurement(cur, jersey_fac, "gross_sqft", 120000, "2015-12-31", "sqft")

    conn.commit()


def populate_distractor_data(conn: sqlite3.Connection):
    """Add a variety of irrelevant rows, dates and measurement types."""
    cur = conn.cursor()

    # Some additional locations / facilities
    extra_locations = [
        ("arlington", "virginia"),
        ("sandy", "utah"),
        ("menlo park", "california"),
        ("new york", "new york"),
        ("chicago", "illinois"),
        ("dallas", "texas"),
        ("denver", "colorado"),
    ]

    # Random seed for deterministic but pseudo-random filler
    random.seed(42)

    for city, state in extra_locations:
        loc_id = add_location(cur, city, state)
        # between 1 and 3 facilities per location
        for _ in range(random.randint(1, 3)):
            fac_id = add_facility(cur, loc_id, tag=random.choice(["primary", "backup", "leased"]))

            # Generate measurements over several dates & types
            base_sqft = random.randint(25000, 150000)
            for year in range(2013, 2017):
                as_of = f"{year}-12-31"
                net_val = base_sqft * (1 + random.uniform(-0.1, 0.1))  # small variation
                gross_val = net_val * 1.15
                emp_cnt = random.randint(50, 800)

                add_measurement(cur, fac_id, "net_sqft", round(net_val), as_of, "sqft")
                add_measurement(cur, fac_id, "gross_sqft", round(gross_val), as_of, "sqft")
                add_measurement(cur, fac_id, "employee_cnt", emp_cnt, as_of, "people")

    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def generate_database(db_path: str):
    reset_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_distractor_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
