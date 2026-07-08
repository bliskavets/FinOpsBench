import argparse
import os
import random
import sqlite3
from pathlib import Path


def create_augmented_finance_db(path: str, seed: int = 42):
    """Create a more elaborate SQLite database that models Welltower's
    2016 consolidated portfolio (plus some deliberately distracting data).

    Schema (high-level):
    ------------------------------------------------------------------
    property_types
        id INTEGER  PK
        name TEXT   UNIQUE

    properties
        id INTEGER  PK
        type_id INTEGER  FK -> property_types(id)
        location TEXT            -- purely decorative
        acquisition_year INTEGER -- year the property was put in service

    portfolio_membership
        property_id INTEGER   FK -> properties(id)
        year INTEGER          -- fiscal year of membership record
        included INTEGER      -- 1 if counted in consolidated NOI, else 0

    The question we ultimately care about can be answered by counting the
    number of *included* properties for a given *year* grouped by property
    type.  All other tables/rows merely add noise.
    """

    random.seed(seed)

    # ------------------------------------------------------------------
    # Ensure parent directory exists and then (re-)create the DB file.
    # ------------------------------------------------------------------
    path = Path(path)
    if path.exists():
        path.unlink()  # start fresh each generation
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) property_types
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE property_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # 2) properties (individual assets)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id INTEGER NOT NULL,
            location TEXT,
            acquisition_year INTEGER,
            FOREIGN KEY(type_id) REFERENCES property_types(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # 3) portfolio_membership (year-specific inclusion flag)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE portfolio_membership (
            property_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            included INTEGER NOT NULL CHECK (included IN (0,1)),
            FOREIGN KEY(property_id) REFERENCES properties(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert canonical property types PLUS red-herrings
    # ------------------------------------------------------------------
    canonical_types = [
        "triple-net",
        "seniors housing operating",
        "outpatient medical",
    ]

    distractor_types = [
        "industrial logistics",  # never included in 2016
        "medical office development",  # in development stage
    ]

    all_types = canonical_types + distractor_types

    type_id_map = {}
    for name in all_types:
        cur.execute("INSERT INTO property_types (name) VALUES (?)", (name,))
        type_id_map[name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Helper – fabricate a pseudo US/CA/UK location string
    # ------------------------------------------------------------------
    def random_location():
        cities = [
            "Boston", "Dallas", "Seattle", "Toronto", "Chicago", "London",
            "Vancouver", "Phoenix", "Atlanta", "Manchester",
        ]
        return random.choice(cities)

    # ------------------------------------------------------------------
    # Insert properties **and** portfolio membership rows.
    # We purposefully create *more* properties than are counted in 2016;
    # only those whose portfolio_membership.included == 1 AND year == 2016
    # should be tallied.
    # ------------------------------------------------------------------

    INCLUDED_2016_COUNTS = {
        "triple-net": 631,
        "seniors housing operating": 420,
        "outpatient medical": 262,
    }

    EXTRA_NOT_INCLUDED_2016 = {
        "triple-net": 19,   # additional assets not counted in 2016
        "seniors housing operating": 10,
        "outpatient medical": 0,
        "industrial logistics": 100,
        "medical office development": 75,
    }

    current_id = 1  # autoincrement key placeholder (for reproducibility)

    for p_type in all_types:
        type_id = type_id_map[p_type]

        # 1) Insert the properties that ARE counted in the 2016 portfolio
        for _ in range(INCLUDED_2016_COUNTS.get(p_type, 0)):
            cur.execute(
                "INSERT INTO properties (id, type_id, location, acquisition_year) VALUES (?,?,?,?)",
                (
                    current_id,
                    type_id,
                    random_location(),
                    random.choice([2011, 2012, 2013, 2014, 2015, 2016]),
                ),
            )
            # Mark as included for year 2016
            cur.execute(
                "INSERT INTO portfolio_membership (property_id, year, included) VALUES (?,?,1)",
                (current_id, 2016),
            )
            # Randomly mark inclusion for previous years as well
            for yr in [2014, 2015]:
                cur.execute(
                    "INSERT INTO portfolio_membership (property_id, year, included) VALUES (?,?,1)",
                    (current_id, yr),
                )
            current_id += 1

        # 2) Insert *extra* properties that are NOT included in 2016
        for _ in range(EXTRA_NOT_INCLUDED_2016.get(p_type, 0)):
            cur.execute(
                "INSERT INTO properties (id, type_id, location, acquisition_year) VALUES (?,?,?,?)",
                (
                    current_id,
                    type_id,
                    random_location(),
                    random.choice([2010, 2011, 2012, 2013, 2014, 2015, 2016]),
                ),
            )
            # These assets are *not* part of the 2016 consolidated NOI
            cur.execute(
                "INSERT INTO portfolio_membership (property_id, year, included) VALUES (?,?,0)",
                (current_id, 2016),
            )
            # But maybe they were (or will be) included in other years – noise.
            if random.random() < 0.5:
                cur.execute(
                    "INSERT INTO portfolio_membership (property_id, year, included) VALUES (?,?,1)",
                    (current_id, 2017),
                )
            current_id += 1

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented synthetic SQLite DB will be written",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)
