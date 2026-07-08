import argparse
import sqlite3
from pathlib import Path


#############################################
# Synthetic database (augmented complexity) #
#############################################

"""
This script builds a *richer* version of the synthetic finance database used in
previous steps.  The goal is to keep the key figures intact while surrounding
them with additional, realistically-looking but ultimately irrelevant data so
that tool-driven agents have to navigate several hops (tables & joins) to reach
those key figures.

Schema overview
---------------
1. regions
   id  | name
   -------------------------
   INT | TEXT

2. countries
   id  | name       | region_id | is_domestic
   -------------------------------------------
   INT | TEXT       | INT       | INT (0/1)

   Exactly one country (United States) has is_domestic = 1.  Everything else is
   considered international.

3. site_acquisitions
   id  | year | country_id | sites_built
   --------------------------------------
   INT | INT  | INT        | INT

Additional noise rows for other years and regions are inserted so that an agent
cannot trivially aggregate by year without filtering by year and domestic
status.
"""


# -------------------------
#   Data to be inserted
# -------------------------

REGIONS = [
    (1, "North America"),
    (2, "Latin America"),
    (3, "Asia"),
]

COUNTRIES = [
    # id, name, region_id, is_domestic (1 = U.S. domestic)
    (1, "United States", 1, 1),
    (2, "Canada", 1, 0),  # geographically close but still "international" for the co.
    (3, "Mexico", 2, 0),
    (4, "Brazil", 2, 0),
    (5, "Chile", 2, 0),
    (6, "Peru", 2, 0),
    (7, "Colombia", 2, 0),
    (8, "India", 3, 0),
]

# Helper to build rows for the site_acquisitions fact table
SITE_ROWS = []
row_id = 1

# --- 2010 (figures that matter for the final answer) ---
_2010_COUNTRY_SPLIT = {
    1: 947,   # United States (domestic)
    8: 4100,  # India
    3: 900,   # Mexico
    4: 800,   # Brazil
    5: 350,   # Chile
    6: 300,   # Peru
    7: 415,   # Colombia
    2: 0,     # Canada (no acquisitions, still there as distractor)
}
for country_id, sites in _2010_COUNTRY_SPLIT.items():
    SITE_ROWS.append((row_id, 2010, country_id, sites))
    row_id += 1

# --- 2009 --- (kept for historical continuity)
_2009_COUNTRY_SPLIT = {
    1: 528,
    8: 2000,
    3: 400,
    4: 300,
    5: 150,
    6: 100,
    7: 72,
    2: 0,
}
for c_id, s in _2009_COUNTRY_SPLIT.items():
    SITE_ROWS.append((row_id, 2009, c_id, s))
    row_id += 1

# --- 2008 --- (additional noise)
_2008_COUNTRY_SPLIT = {
    1: 160,
    8: 500,
    3: 90,
    4: 80,
    5: 55,
    6: 40,
    7: 36,
    2: 0,
}
for c_id, s in _2008_COUNTRY_SPLIT.items():
    SITE_ROWS.append((row_id, 2008, c_id, s))
    row_id += 1

# --- 2011 (future year – adds extra distraction) ---
_2011_COUNTRY_SPLIT = {
    1: 1100,
    8: 5000,
    3: 950,
    4: 850,
    5: 380,
    6: 320,
    7: 450,
    2: 70,
}
for c_id, s in _2011_COUNTRY_SPLIT.items():
    SITE_ROWS.append((row_id, 2011, c_id, s))
    row_id += 1


def create_augmented_db(db_path: Path):
    # Make sure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist so reruns overwrite cleanly
    cur.executescript(
        """
        DROP TABLE IF EXISTS site_acquisitions;
        DROP TABLE IF EXISTS countries;
        DROP TABLE IF EXISTS regions;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE regions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE countries (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            region_id INTEGER NOT NULL,
            is_domestic INTEGER NOT NULL CHECK(is_domestic IN (0,1)),
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE site_acquisitions (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            country_id INTEGER NOT NULL,
            sites_built INTEGER NOT NULL,
            FOREIGN KEY (country_id) REFERENCES countries(id)
        );
        """
    )

    # Insert dimension data
    cur.executemany("INSERT INTO regions(id, name) VALUES (?, ?);", REGIONS)
    cur.executemany("INSERT INTO countries(id, name, region_id, is_domestic) VALUES (?, ?, ?, ?);", COUNTRIES)

    # Insert fact data
    cur.executemany(
        "INSERT INTO site_acquisitions(id, year, country_id, sites_built) VALUES (?, ?, ?, ?);",
        SITE_ROWS,
    )

    conn.commit()
    conn.close()


############################
# CLI entry-point wrapper  #
############################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
