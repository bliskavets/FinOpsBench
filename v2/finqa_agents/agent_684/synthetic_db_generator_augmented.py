import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple
import random

"""
Augmented synthetic database generator for the Industrial Packaging scenario.

Compared with the minimal database, this version introduces a richer schema:

1. industrial_packaging_total_sales
   • year  INTEGER   PRIMARY KEY
   • total_sales_billion REAL

2. regions
   • region_id INTEGER PRIMARY KEY AUTOINCREMENT
   • region_name TEXT UNIQUE NOT NULL

3. industrial_packaging_region_sales
   • year INTEGER
   • region_id INTEGER
   • sales_billion REAL
   • PRIMARY KEY (year, region_id)
   • FOREIGN KEY (year)   REFERENCES industrial_packaging_total_sales (year)
   • FOREIGN KEY (region_id) REFERENCES regions (region_id)

4. industrial_packaging_monthly_sales  – granular data that sum-up to the yearly
   • year INTEGER
   • month INTEGER  (1-12)
   • region_id INTEGER
   • sales_million REAL
   • PRIMARY KEY (year, month, region_id)

5. other_segment_sales – a distracting table unrelated to the final answer
   • year INTEGER
   • segment TEXT
   • sales_billion REAL
   • PRIMARY KEY (year, segment)

The numbers that matter for the evaluation question remain identical:
   – Total Industrial Packaging sales   (2013): 14.8 billion
   – North-American regional sales      (2013): 12.5 billion
Every other figure is filler / decoy data to increase task complexity.
"""

# ----------------------------------------------------------------------------
# Helper routines
# ----------------------------------------------------------------------------

SEED = 42  # deterministic pseudo-randomness so the db is reproducible
random.seed(SEED)


def initialise_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS industrial_packaging_monthly_sales;
        DROP TABLE IF EXISTS industrial_packaging_region_sales;
        DROP TABLE IF EXISTS other_segment_sales;
        DROP TABLE IF EXISTS industrial_packaging_total_sales;
        DROP TABLE IF EXISTS regions;
        """
    )

    cur.executescript(
        """
        CREATE TABLE industrial_packaging_total_sales (
            year INTEGER PRIMARY KEY,
            total_sales_billion REAL NOT NULL
        );

        CREATE TABLE regions (
            region_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE industrial_packaging_region_sales (
            year INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            sales_billion REAL NOT NULL,
            PRIMARY KEY (year, region_id),
            FOREIGN KEY (year)      REFERENCES industrial_packaging_total_sales(year),
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );

        CREATE TABLE industrial_packaging_monthly_sales (
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            sales_million REAL NOT NULL,
            PRIMARY KEY (year, month, region_id),
            FOREIGN KEY (year, region_id) REFERENCES industrial_packaging_region_sales(year, region_id)
        );

        /* Irrelevant but realistic noise */
        CREATE TABLE other_segment_sales (
            year INTEGER NOT NULL,
            segment TEXT NOT NULL,
            sales_billion REAL NOT NULL,
            PRIMARY KEY (year, segment)
        );
        """
    )
    conn.commit()


# ----------------------------------------------------------------------------
# Data population helpers
# ----------------------------------------------------------------------------

def insert_regions(cur) -> None:
    region_names = [
        "North America",
        "EMEA",
        "Latin America",
        "Asia Pacific",
    ]
    cur.executemany("INSERT INTO regions (region_name) VALUES (?);", [(r,) for r in region_names])


def insert_total_sales(cur):
    totals = [
        (2011, 10.4),
        (2012, 13.3),
        (2013, 14.8),  # <- year of interest
        (2014, 15.2),  # decoy future year
    ]
    cur.executemany(
        "INSERT INTO industrial_packaging_total_sales (year, total_sales_billion) VALUES (?, ?);",
        totals,
    )


def insert_region_sales(cur):
    # Helper to map region name → region_id
    cur.execute("SELECT region_id, region_name FROM regions;")
    id_map = {name: rid for rid, name in cur.fetchall()}

    regional_rows: List[Tuple[int, int, float]] = [
        # 2011
        (2011, id_map["North America"], 8.6),
        (2011, id_map["EMEA"], 1.1),
        (2011, id_map["Latin America"], 0.7),
        (2011, id_map["Asia Pacific"], 0.0),  # insignificant / zero sales
        # 2012
        (2012, id_map["North America"], 11.6),
        (2012, id_map["EMEA"], 1.0),
        (2012, id_map["Latin America"], 0.7),
        (2012, id_map["Asia Pacific"], 0.0),
        # 2013  – NUMBERS CRITICAL FOR ANSWER
        (2013, id_map["North America"], 12.5),
        (2013, id_map["EMEA"], 1.3),
        (2013, id_map["Latin America"], 1.0),
        (2013, id_map["Asia Pacific"], 0.0),
        # 2014  – decoy
        (2014, id_map["North America"], 12.8),
        (2014, id_map["EMEA"], 1.4),
        (2014, id_map["Latin America"], 1.0),
        (2014, id_map["Asia Pacific"], 0.0),
    ]
    cur.executemany(
        "INSERT INTO industrial_packaging_region_sales (year, region_id, sales_billion) VALUES (?, ?, ?);",
        regional_rows,
    )


# --------------------------  Monthly detail generation  ----------------------

def distribute_into_months(yearly_billion: float) -> List[float]:
    """Return a list of 12 floats (millions) that sum to yearly_billion*1000."""
    yearly_million = yearly_billion * 1_000
    # Simple deterministic seasonal pattern using sine-like weights
    base_pattern = [1.0 + 0.05 * (-1) ** m for m in range(12)]  # alternate +5%/-5%
    total_weight = sum(base_pattern)
    monthly = [(w / total_weight) * yearly_million for w in base_pattern]
    # Round to 2 decimal places for neatness
    return [round(v, 2) for v in monthly]


def insert_monthly_sales(cur):
    # Build a region_name → id mapping
    cur.execute("SELECT region_id, region_name FROM regions;")
    id_map = {name: rid for rid, name in cur.fetchall()}

    target_rows = []

    # We only generate monthly granularity for 2013 to keep DB size reasonable.
    for region_name, yearly_billion in [
        ("North America", 12.5),
        ("EMEA", 1.3),
        ("Latin America", 1.0),
    ]:
        monthly_vals = distribute_into_months(yearly_billion)
        rid = id_map[region_name]
        for month_idx, sales_million in enumerate(monthly_vals, start=1):
            target_rows.append((2013, month_idx, rid, sales_million))

    cur.executemany(
        """
        INSERT INTO industrial_packaging_monthly_sales (year, month, region_id, sales_million)
        VALUES (?, ?, ?, ?);
        """,
        target_rows,
    )


# ----------------------------  Noise / decoy data  ---------------------------

def insert_decoy_other_segment(cur):
    segments = ["Consumer Packaging", "Printing Papers", "Cellulose Fibres"]
    rows = []
    for yr in (2011, 2012, 2013, 2014):
        for seg in segments:
            # random decoy numbers between 2 and 6 billion
            val = round(random.uniform(2.0, 6.0), 2)
            rows.append((yr, seg, val))
    cur.executemany(
        "INSERT INTO other_segment_sales (year, segment, sales_billion) VALUES (?, ?, ?);",
        rows,
    )


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def populate_database(conn: sqlite3.Connection):
    cur = conn.cursor()
    insert_regions(cur)
    insert_total_sales(cur)
    insert_region_sales(cur)
    insert_monthly_sales(cur)
    insert_decoy_other_segment(cur)
    conn.commit()


def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        initialise_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(Path(args.output))