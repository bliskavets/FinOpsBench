import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
-------------------------------------------------------------------------------
 Augmented Synthetic Database Generator
-------------------------------------------------------------------------------
This script creates a *richer* SQLite database than the minimal version used
in step-2.  The goal is to make the retrieval path for the correct answer
longer and to include misleading / irrelevant information that might lure an
agentic model into wrong branches.

Schema overview (all primary-key columns are INTEGER AUTOINCREMENT):

1. years
   • year_id       – surrogate key
   • calendar_year – e.g. 2015

2. asset_classes
   • asset_class_id – surrogate key
   • name           – e.g. "fixed income"
   • top_category   – a broad bucket ("long-term", "liquidity", etc.)

3. aus_values
   • aus_id         – surrogate key
   • year_id        – FK → years.year_id
   • asset_class_id – FK → asset_classes.asset_class_id
   • avg_aus_bln    – value in *billions*

4. region_breakdown   (NOT needed for the answer – distraction)
   • region_id       – surrogate key
   • region_name     – e.g. "EMEA"

5. regional_aus (Irrelevant noise)
   • region_aus_id   – surrogate key
   • region_id       – FK → region_breakdown
   • year_id         – FK → years
   • asset_class_id  – FK → asset_classes
   • avg_aus_bln     – value in billions (fabricated)

The data necessary to compute the *share of fixed-income within total
long-term assets for 2015* is still present but now lives across multiple
tables.
-------------------------------------------------------------------------------
"""

# ----------------------------------------------------------------------------
# Raw data (canonical source)
# ----------------------------------------------------------------------------

aus_raw: List[Tuple[int, str, float]] = [
    # year, asset_class_name, value (billions)
    # 2016
    (2016, "alternative investments", 149),
    (2016, "equity", 256),
    (2016, "fixed income", 578),
    (2016, "total long-term", 983),
    (2016, "liquidity products", 326),
    (2016, "total assets", 1309),
    # 2015
    (2015, "alternative investments", 145),
    (2015, "equity", 247),
    (2015, "fixed income", 530),
    (2015, "total long-term", 922),
    (2015, "liquidity products", 272),
    (2015, "total assets", 1194),
    # 2014
    (2014, "alternative investments", 145),
    (2014, "equity", 225),
    (2014, "fixed income", 499),
    (2014, "total long-term", 869),
    (2014, "liquidity products", 248),
    (2014, "total assets", 1117),
]

# Some *extra* irrelevant asset classes & years to increase search space
noise_asset_classes: List[Tuple[int, str, float]] = [
    (2013, "infrastructure", 55),
    (2013, "real estate", 88),
]

aus_raw.extend(noise_asset_classes)

# Map asset class → broad category (helps demonstrate multi-hop reasoning)
category_mapping = {
    "alternative investments": "long-term",
    "equity": "long-term",
    "fixed income": "long-term",
    "total long-term": "aggregates",
    "liquidity products": "liquidity",
    "total assets": "aggregates",
    "infrastructure": "long-term",
    "real estate": "long-term",
}

# Dummy regional names
regions = ["Americas", "EMEA", "APAC"]

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE asset_classes (
            asset_class_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            top_category TEXT NOT NULL
        );

        CREATE TABLE aus_values (
            aus_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            asset_class_id INTEGER NOT NULL,
            avg_aus_bln REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (asset_class_id) REFERENCES asset_classes(asset_class_id)
        );

        -- distraction tables (not used in correct solution)
        CREATE TABLE region_breakdown (
            region_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE regional_aus (
            region_aus_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            asset_class_id INTEGER NOT NULL,
            avg_aus_bln REAL NOT NULL,
            FOREIGN KEY (region_id) REFERENCES region_breakdown(region_id),
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (asset_class_id) REFERENCES asset_classes(asset_class_id)
        );
        """
    )


def populate_dimension_tables(cur: sqlite3.Cursor):
    # Insert years
    years_seen = set()
    for year, _name, _v in aus_raw:
        years_seen.add(year)
    for yr in sorted(years_seen):
        cur.execute("INSERT INTO years (calendar_year) VALUES (?);", (yr,))

    # Insert asset classes
    for _year, aclass, _v in aus_raw:
        cur.execute(
            "INSERT OR IGNORE INTO asset_classes (name, top_category) VALUES (?, ?);",
            (aclass.lower(), category_mapping.get(aclass.lower(), "other")),
        )

    # Insert regions (noise)
    for reg in regions:
        cur.execute("INSERT INTO region_breakdown (region_name) VALUES (?);", (reg,))


def populate_fact_tables(cur: sqlite3.Cursor):
    # Helper to get surrogate keys quickly
    def get_year_id(yr: int) -> int:
        (yid,) = cur.execute(
            "SELECT year_id FROM years WHERE calendar_year = ?;", (yr,)
        ).fetchone()
        return yid

    def get_asset_id(name: str) -> int:
        (aid,) = cur.execute(
            "SELECT asset_class_id FROM asset_classes WHERE name = ?;", (name.lower(),)
        ).fetchone()
        return aid

    # Insert canonical AUS values
    for year, aclass, value in aus_raw:
        cur.execute(
            """
            INSERT INTO aus_values (year_id, asset_class_id, avg_aus_bln)
            VALUES (?, ?, ?);
            """,
            (
                get_year_id(year),
                get_asset_id(aclass),
                value,
            ),
        )

    # Generate random regional data just to fill the distracting tables
    import random

    for year in {r[0] for r in aus_raw}:
        for region in regions:
            for aclass in ["equity", "fixed income", "liquidity products"]:
                cur.execute(
                    """
                    INSERT INTO regional_aus (region_id, year_id, asset_class_id, avg_aus_bln)
                    VALUES (
                        (SELECT region_id FROM region_breakdown WHERE region_name = ?),
                        (SELECT year_id FROM years WHERE calendar_year = ?),
                        (SELECT asset_class_id FROM asset_classes WHERE name = ?),
                        ?
                    );
                    """,
                    (
                        region,
                        year,
                        aclass,
                        round(random.uniform(10, 300), 2),  # fabricated noise
                    ),
                )


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_dimension_tables(cur)
    populate_fact_tables(cur)

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic SQLite DB for AUS data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()
