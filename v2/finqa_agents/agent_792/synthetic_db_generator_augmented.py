#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py

Step 5 – create an *augmented* (more complex) SQLite database that
extends the minimal version produced earlier.  The goal is to make the
data model richer so that the agent has to traverse more hops (tables &
rows) to get to the answer while still keeping the correct answer
reachable.

Target question recap
---------------------
"What is the total square footage of properties charged to SG&A and not
 cost of sales?"  — The correct answer remains **300 000**.

Schema overview
---------------
1. classifications
       id   INTEGER PK
       name TEXT UNIQUE               -- e.g. 'SG&A', 'Cost of Sales'

2. properties
       id                INTEGER PK
       name              TEXT
       location          TEXT
       classification_id INTEGER FK → classifications(id)

3. buildings
       id             INTEGER PK
       property_id    INTEGER FK → properties(id)
       label          TEXT           -- descriptive name of each building
       square_footage INTEGER        -- footage for *this* building only

Only table `buildings` stores square footage; therefore obtaining the
figure for a property requires aggregating across all its buildings, and
obtaining the SG&A total requires an additional join to `properties` &
`classifications`.

Run with:
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

###############################################################################
# Static data used to populate the DB
###############################################################################

# (name,)
CLASSIFICATIONS = [
    ("SG&A",),
    ("Cost of Sales",),
    ("R&D",),
    ("Other",),
]

# (name, location, classification_name)
PROPERTIES = [
    ("Store Support Center", "Brentwood, Tennessee", "SG&A"),
    ("Merchandising Innovation Center", "Nashville, Tennessee", "SG&A"),
    ("Petsense Corporate Headquarters", "Scottsdale, Arizona", "SG&A"),
    # Distractors
    ("Northwest Research Lab", "Portland, Oregon", "R&D"),
    ("Franklin Distribution Center", "Franklin, Kentucky", "Cost of Sales"),
    ("Macon Distribution Center", "Macon, Georgia", "Cost of Sales"),
    ("Casa Grande Distribution Center", "Casa Grande, Arizona", "Cost of Sales"),
    ("Future Concept Store", "Austin, Texas", "Other"),
]

# (property_name, building_label, square_footage)
BUILDINGS = [
    # Split SG&A properties into several buildings so aggregation is required
    ("Store Support Center", "Main Office", 180_000),
    ("Store Support Center", "Warehouse Annex", 80_000),  # → 260 000

    ("Merchandising Innovation Center", "Innovation Lab", 20_000),
    ("Merchandising Innovation Center", "Office Space", 12_000),  # → 32 000

    ("Petsense Corporate Headquarters", "HQ Building", 8_000),  # → 8 000

    # R&D property – irrelevant
    ("Northwest Research Lab", "Wet Lab", 25_000),
    ("Northwest Research Lab", "Computational Wing", 15_000),

    # Cost-of-sales distribution centres – irrelevant
    ("Franklin Distribution Center", "Main Warehouse", 633_000),
    ("Franklin Distribution Center", "Cold Storage", 200_000),
    ("Macon Distribution Center", "Main Warehouse", 684_000),
    ("Casa Grande Distribution Center", "Logistics Hub", 650_000),

    # "Other" classification example
    ("Future Concept Store", "Retail Floor", 45_000),
    ("Future Concept Store", "Training Rooms", 10_000),
]

###############################################################################
# Helpers to build the database
###############################################################################

def create_schema(con: sqlite3.Connection):
    """Create tables with the augmented schema."""
    con.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS classifications (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS properties (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            name              TEXT NOT NULL,
            location          TEXT NOT NULL,
            classification_id INTEGER NOT NULL,
            FOREIGN KEY (classification_id)
                REFERENCES classifications(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS buildings (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id    INTEGER NOT NULL,
            label          TEXT NOT NULL,
            square_footage INTEGER NOT NULL,
            FOREIGN KEY (property_id)
                REFERENCES properties(id)
                ON DELETE CASCADE
        );
        """
    )
    con.commit()


def populate(con: sqlite3.Connection):
    """Insert the hard-coded synthetic rows into the freshly-created DB."""
    # Insert classifications and build a lookup dict name → id
    con.executemany("INSERT INTO classifications (name) VALUES (?);", CLASSIFICATIONS)
    cur = con.execute("SELECT id, name FROM classifications;")
    class_map = {row["name"]: row["id"] for row in cur.fetchall()}

    # Insert properties and capture mapping name → id for FK use
    property_id_map: dict[str, int] = {}
    for name, location, class_name in PROPERTIES:
        class_id = class_map[class_name]
        cur = con.execute(
            "INSERT INTO properties (name, location, classification_id) VALUES (?, ?, ?);",
            (name, location, class_id),
        )
        property_id_map[name] = cur.lastrowid

    # Insert buildings using the FK to the properties table
    for prop_name, label, sqft in BUILDINGS:
        prop_id = property_id_map[prop_name]
        con.execute(
            "INSERT INTO buildings (property_id, label, square_footage) VALUES (?, ?, ?);",
            (prop_id, label, sqft),
        )

    con.commit()

###############################################################################
# CLI wrapper
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (will be overwritten if already present)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time for idempotency

    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row  # allows dict-like row access
        create_schema(con)
        populate(con)

    print(f"Augmented synthetic database created at '{db_path.resolve()}'.")


if __name__ == "__main__":
    main()