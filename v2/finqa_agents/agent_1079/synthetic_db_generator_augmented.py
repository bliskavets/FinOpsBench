import argparse
import os
import sqlite3
import random

"""
This **augmented** generator produces a richer SQLite database than the
minimal one built in step-2.  The aim is to lengthen the reasoning path and to
inject some distracting information, while still allowing the correct
percentage-change answer to be recovered.

Schema (only the pieces relevant for the question are documented):

1. regions
   id   INTEGER  PRIMARY KEY AUTOINCREMENT
   name TEXT     UNIQUE              -- e.g. "us", "non-us", "europe", ...

2. short_duration_advances
   year               INTEGER        -- calendar year
   region_id          INTEGER        -- FK → regions.id
   avg_advances_mil   REAL           -- average advances (millions USD)
   PRIMARY KEY (year, region_id)

3. long_term_debt           -- completely irrelevant noise
4. interest_bearing_assets  -- more noise

Only rows for the regions that matter ("us" and "non-us") contain true figures
borrowed from the scenario; rows for the other regions are random filler.
"""

TRUE_NUMBERS = {
    # (year, region) -> avg advances in millions
    (2012, "us"): 1972.0,
    (2013, "us"): 2356.0,
    (2014, "us"): 2355.0,
    (2012, "non-us"): 1393.0,
    (2013, "non-us"): 1393.0,
    (2014, "non-us"): 1512.0,
}

DISTRACTING_REGIONS = ["europe", "asia", "latam"]
YEARS = [2012, 2013, 2014]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS short_duration_advances (
            year             INTEGER,
            region_id        INTEGER,
            avg_advances_mil REAL,
            PRIMARY KEY(year, region_id),
            FOREIGN KEY(region_id) REFERENCES regions(id)
        );
        """
    )

    # Irrelevant noise tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS long_term_debt (
            year INTEGER PRIMARY KEY,
            amount_bil REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_bearing_assets (
            year INTEGER PRIMARY KEY,
            amount_bil REAL
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Regions --------------------------------------------------------------
    all_regions = ["us", "non-us", *DISTRACTING_REGIONS]
    for r in all_regions:
        cur.execute("INSERT OR IGNORE INTO regions(name) VALUES (?);", (r,))

    # Build a mapping name -> id for FK insertion
    cur.execute("SELECT id, name FROM regions;")
    region_id_map = {name: rid for rid, name in cur.fetchall()}

    # 2) short_duration_advances ---------------------------------------------
    rows = []
    for year in YEARS:
        for region in all_regions:
            key = (year, region)
            if key in TRUE_NUMBERS:
                value = TRUE_NUMBERS[key]
            else:
                # Totally irrelevant random-ish value (between 500 and 4000)
                value = round(random.uniform(500, 4000), 1)
            rows.append((year, region_id_map[region], value))

    cur.executemany(
        "INSERT OR REPLACE INTO short_duration_advances(year, region_id, avg_advances_mil) VALUES (?, ?, ?);",
        rows,
    )

    # 3) Fill noise tables ----------------------------------------------------
    for year in YEARS:
        cur.execute(
            "INSERT OR REPLACE INTO long_term_debt(year, amount_bil) VALUES(?, ?);",
            (year, round(random.uniform(5, 15), 2)),
        )
        cur.execute(
            "INSERT OR REPLACE INTO interest_bearing_assets(year, amount_bil) VALUES(?, ?);",
            (year, round(random.uniform(8, 20), 2)),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite file",
    )
    args = parser.parse_args()

    # Ensure directory exists and remove previous DB, if any
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()