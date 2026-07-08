import argparse
import sqlite3
import random
from pathlib import Path


def create_tables(cur):
    """Create a richer schema that splits entities across multiple tables to add indirection.
    Tables:
      1. regions                – master data about each market/region.
      2. quarterly_crack_spreads – raw quarterly crack-spread figures.
      3. annual_crack_spreads    – pre-computed (and audited) annual averages.
    """

    # Make the script idempotent by dropping existing tables if they exist.
    cur.executescript(
        """
        DROP TABLE IF EXISTS annual_crack_spreads;
        DROP TABLE IF EXISTS quarterly_crack_spreads;
        DROP TABLE IF EXISTS regions;
        """
    )

    # 1. Regions / Markets reference table
    cur.execute(
        """
        CREATE TABLE regions (
            region_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            shorthand   TEXT,
            geography   TEXT,
            description TEXT
        );
        """
    )

    # 2. Quarterly figures (granular operational data)
    cur.execute(
        """
        CREATE TABLE quarterly_crack_spreads (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            quarter    INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            spread     REAL    NOT NULL,
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );
        """
    )

    # 3. Annual figures (management/financial reporting layer)
    cur.execute(
        """
        CREATE TABLE annual_crack_spreads (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            spread     REAL    NOT NULL,
            source     TEXT    DEFAULT 'audited',
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );
        """
    )


def seed_regions(cur):
    """Insert a mix of relevant and irrelevant regions/markets."""
    regions = [
        ("chicago lls 6-3-2-1", "CHI", "USA – Midwest", "6-3-2-1 crack spread using LLS crude, representative for Chicago refiners"),
        ("us gulf coast lls 6-3-2-1", "USGC", "USA – Gulf Coast", "6-3-2-1 crack spread using LLS crude, representative for U.S. Gulf Coast refiners"),
        # Distractor / decoy markets
        ("midwest wti 3-2-1", "MID-WTI", "USA – Midwest", "3-2-1 crack spread based on WTI crude"),
        ("northwest europe brent 5-3-2", "NWE", "Europe", "5-3-2 crack spread based on Brent"),
    ]

    cur.executemany(
        """
        INSERT INTO regions (name, shorthand, geography, description)
        VALUES (?, ?, ?, ?);
        """,
        regions,
    )


def get_region_id(cur, region_name: str) -> int:
    row = cur.execute(
        "SELECT region_id FROM regions WHERE name = ?;",
        (region_name,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Region '{region_name}' not found (should have been seeded beforehand).")
    return row[0]


def seed_quarterly_data(cur):
    """Populate quarterly crack-spread data for 2008 plus dummy data for other years.
    Only 2008 data for the two key regions are required to answer the task, but we
    add additional rows to increase search space complexity.
    """
    # Source figures from the disclosure (dollars per barrel)
    chicago_2008_q = [0.07, 2.71, 7.81, 2.31]
    gulf_2008_q = [1.39, 1.99, 6.32, -0.01]

    # Fetch FK IDs
    chicago_id = get_region_id(cur, "chicago lls 6-3-2-1")
    gulf_id = get_region_id(cur, "us gulf coast lls 6-3-2-1")

    # Helper to insert row list
    def _rows(region_id, year, spreads):
        return [ (region_id, year, qtr+1, spread) for qtr, spread in enumerate(spreads) ]

    rows = []
    rows += _rows(chicago_id, 2008, chicago_2008_q)
    rows += _rows(gulf_id,     2008, gulf_2008_q)

    # Insert some decoy quarterly data for other regions/years (randomised values)
    random.seed(42)
    for region_name in ["midwest wti 3-2-1", "northwest europe brent 5-3-2"]:
        rid = get_region_id(cur, region_name)
        for year in (2007, 2008, 2009):
            spreads = [round(random.uniform(0.5, 10.0), 2) for _ in range(4)]
            rows += _rows(rid, year, spreads)

    cur.executemany(
        """
        INSERT INTO quarterly_crack_spreads (region_id, year, quarter, spread)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )


def seed_annual_data(cur):
    """Insert annual averages that will be needed for the official answer, plus noise."""
    chicago_id = get_region_id(cur, "chicago lls 6-3-2-1")
    gulf_id = get_region_id(cur, "us gulf coast lls 6-3-2-1")

    # True audited 2008 averages from disclosure
    annual_rows = [
        (chicago_id, 2008, 3.27, "audited"),
        (gulf_id,    2008, 2.45, "audited"),
    ]

    # Insert some fraudulent / estimated / irrelevant numbers to mislead naïve agents
    random.seed(123)
    all_region_ids = [row[0] for row in cur.execute("SELECT region_id FROM regions;").fetchall()]
    for rid in all_region_ids:
        for year in (2007, 2009):
            annual_rows.append((rid, year, round(random.uniform(0.8, 9.5), 2), "unaudited"))
        # Add an alternative 2008 estimate that differs slightly (noise)
        if rid not in (chicago_id, gulf_id):
            annual_rows.append((rid, 2008, round(random.uniform(0.8, 9.5), 2), "estimate"))

    cur.executemany(
        """
        INSERT INTO annual_crack_spreads (region_id, year, spread, source)
        VALUES (?, ?, ?, ?);
        """,
        annual_rows,
    )


def create_augmented_database(db_path: str):
    # Ensure the directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    seed_regions(cur)
    seed_quarterly_data(cur)
    seed_annual_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for tool testing.")
    parser.add_argument("--output", default="synthetic_finance.db", help="File path for the SQLite DB.")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
