import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic-database generator
-------------------------------------
This generator creates a **richer** schema than the initial version so that an
agent has to navigate multiple tables (and potentially misleading data) to
arrive at the correct answer.  The final schema features three tables:

1. properties
   id  | name | occupied_sqft | country | city | acquired_year

2. leases
   id | property_id | expiration_year | lease_type
   (multiple rows per property; only rows with lease_type = "office" are
    relevant for the question – a possible ‘trap’ for the agent.)

3. business_segments  (irrelevant for the final answer, but increases noise)
   id | segment_name

4. property_segment_map   (many-to-many between properties and segments)
   property_id | segment_id

The original seven Aon properties are inserted **exactly** as in the question
statement.  Additional decoy properties and various non-office leases are also
inserted so naive filtering may yield an incorrect result.
"""

# ------------------------------------------------------
# Data model helpers
# ------------------------------------------------------

PropertyRecord = Tuple[str, int, str, str, int]  # name, sqft, country, city, acquired_year
LeaseRecord = Tuple[int, int, str]  # property_id, expiration_year, lease_type


# ---------------------------------------------------------------------------
# Core data – taken from the scenario (these MUST be present for the answer)
# ---------------------------------------------------------------------------
CORE_PROPERTIES: List[PropertyRecord] = [
    ("4 Overlook Point and other locations, Lincolnshire, Illinois", 1224000, "USA", "Lincolnshire", 2010),
    ("2601 Research Forest Drive, The Woodlands, Texas", 414000, "USA", "The Woodlands", 2010),
    ("DLF City and Unitech Cyber Park, Gurgaon, India", 413000, "India", "Gurgaon", 2010),
    ("200 E. Randolph Street, Chicago, Illinois", 396000, "USA", "Chicago", 2010),
    ("2300 Discovery Drive, Orlando, Florida", 364000, "USA", "Orlando", 2010),
    ("199 Water Street, New York, New York", 319000, "USA", "New York", 2010),
    ("7201 Hewitt Associates Drive, Charlotte, North Carolina", 218000, "USA", "Charlotte", 2010),
]

# Mapping property index in CORE_PROPERTIES -> list of lease-expiration years
CORE_LEASE_YEARS = {
    0: [2017, 2013, 2024],
    1: [2020],
    2: [2014, 2013, 2015],
    3: [2028],
    4: [2020],
    5: [2018],
    6: [2015],
}

# ---------------------------------------------------------------------------
# Decoy / filler data (makes DB larger & more confusing)
# ---------------------------------------------------------------------------
DECOY_PROPERTIES: List[PropertyRecord] = [
    ("One Liberty Plaza, New York, New York", 800000, "USA", "New York", 2008),
    ("500 West Monroe Street, Chicago, Illinois", 750000, "USA", "Chicago", 2012),
    ("10 Hudson Yards, New York, New York", 600000, "USA", "New York", 2016),
    ("North Park Building, Dallas, Texas", 150000, "USA", "Dallas", 2011),
]

DECOY_LEASE_YEARS = {
    0: [2021],
    1: [2022, 2032],
    2: [2025],
    3: [2019, 2023],
}

# Each decoy lease may also include some non-office leases – these are noise.
NON_OFFICE_YEARS = [2020, 2024, 2026]

# Business segments (noise)
SEGMENTS = [
    "HR Solutions",
    "Risk Solutions",
    "Corporate Services",
    "IT & Infrastructure",
]


# ------------------------------------------------------
# Database creation logic
# ------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS property_segment_map;
        DROP TABLE IF EXISTS leases;
        DROP TABLE IF EXISTS properties;
        DROP TABLE IF EXISTS business_segments;

        CREATE TABLE properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            occupied_sqft INTEGER NOT NULL,
            country TEXT,
            city TEXT,
            acquired_year INTEGER
        );

        CREATE TABLE leases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER NOT NULL,
            expiration_year INTEGER NOT NULL,
            lease_type TEXT NOT NULL DEFAULT 'office',
            FOREIGN KEY (property_id) REFERENCES properties(id)
        );

        CREATE TABLE business_segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE property_segment_map (
            property_id INTEGER,
            segment_id INTEGER,
            PRIMARY KEY (property_id, segment_id),
            FOREIGN KEY (property_id) REFERENCES properties(id),
            FOREIGN KEY (segment_id) REFERENCES business_segments(id)
        );
        """
    )
    conn.commit()


def insert_business_segments(conn: sqlite3.Connection):
    cur = conn.cursor()
    for seg in SEGMENTS:
        cur.execute("INSERT INTO business_segments (segment_name) VALUES (?)", (seg,))
    conn.commit()


def insert_properties_and_leases(conn: sqlite3.Connection, props: List[PropertyRecord], lease_year_map) -> None:
    """Insert properties plus their leases. lease_year_map maps index -> List[int]."""
    cur = conn.cursor()
    segment_count = len(SEGMENTS)

    for idx, (name, sqft, country, city, acquired) in enumerate(props):
        cur.execute(
            "INSERT INTO properties (name, occupied_sqft, country, city, acquired_year) VALUES (?,?,?,?,?)",
            (name, sqft, country, city, acquired),
        )
        prop_id = cur.lastrowid

        # Attach 1-2 random segments just as noise
        seg1 = (idx + 1) % segment_count + 1
        seg2 = (idx + 2) % segment_count + 1 if idx % 3 == 0 else None
        cur.execute("INSERT INTO property_segment_map (property_id, segment_id) VALUES (?,?)", (prop_id, seg1))
        if seg2:
            cur.execute("INSERT INTO property_segment_map (property_id, segment_id) VALUES (?,?)", (prop_id, seg2))

        # Real office leases
        for yr in lease_year_map[idx]:
            cur.execute(
                "INSERT INTO leases (property_id, expiration_year, lease_type) VALUES (?,?,?)",
                (prop_id, yr, 'office'),
            )

        # For decoy properties, add a few non-office leases (e.g., storage) for additional noise.
        if props is DECOY_PROPERTIES:  # type: ignore
            for yr in NON_OFFICE_YEARS:
                cur.execute(
                    "INSERT INTO leases (property_id, expiration_year, lease_type) VALUES (?,?,?)",
                    (prop_id, yr, 'storage'),
                )
    conn.commit()


def create_database(output_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)

    create_schema(conn)
    insert_business_segments(conn)

    # Insert core properties & leases (true data required for the answer)
    insert_properties_and_leases(conn, CORE_PROPERTIES, CORE_LEASE_YEARS)

    # Insert decoy data to complicate the environment.
    insert_properties_and_leases(conn, DECOY_PROPERTIES, DECOY_LEASE_YEARS)

    conn.close()


# ------------------------------------------------------
# Entry point
# ------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()