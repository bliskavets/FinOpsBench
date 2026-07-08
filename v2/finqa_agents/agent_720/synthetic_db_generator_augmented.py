import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
An augmented synthetic database generator for the Goldman Sachs AUS scenario.
Compared with the minimal DB created in `synthetic_db_generator.py`, this
version introduces a richer, more realistic schema that splits information
across several tables and adds a considerable amount of distractor data to
make tool-based reasoning more challenging.

Schema (new):
    years
        id INTEGER PK
        calendar_year INTEGER UNIQUE NOT NULL

    asset_classes
        id INTEGER PK
        name TEXT UNIQUE NOT NULL
        top_level_category TEXT NOT NULL               -- e.g. "long-term", "liquidity"

    yearly_asset_values
        id INTEGER PK
        asset_class_id INTEGER FK->asset_classes(id)
        year_id INTEGER FK->years(id)
        amount_billion REAL NOT NULL                  -- stored in billions USD
        source_doc TEXT                               -- e.g. "10-K 2017", extra noise

    quarterly_asset_values                             -- purely distractor
        id INTEGER PK
        asset_class_id INTEGER
        year INTEGER
        quarter INTEGER
        amount_billion REAL

The **only** rows required to answer the target question live in
`yearly_asset_values`, but the agent must join through both `years` and
`asset_classes` to reach them.  Extra rows with unrelated years/asset
classes are generated to act as decoys.
"""

# ---------------------------------------------------------------------------
# Ground-truth numbers for the answer we ultimately expect the agent to
# recover.  These MUST be preserved verbatim even as we add noise elsewhere.
# ---------------------------------------------------------------------------
TRUTHFUL_ALT_INV_VALUES: List[Tuple[int, float]] = [
    (2017, 162.0),
    (2016, 149.0),
    (2015, 145.0),
]

# Some additional years that do not matter to the question but create clutter
ADDITIONAL_YEARS = [2014, 2018, 2019]

# Other asset classes we will sprinkle into the DB as noise
OTHER_ASSET_CLASSES = [
    ("equity", "long-term"),
    ("fixed income", "long-term"),
    ("total long-term aus", "long-term"),
    ("liquidity products", "liquidity"),
    ("total aus", "summary"),
    ("commodities", "alternative"),
    ("hedge funds", "alternative"),
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS asset_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            top_level_category TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_asset_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            amount_billion REAL NOT NULL,
            source_doc TEXT,
            FOREIGN KEY(asset_class_id) REFERENCES asset_classes(id),
            FOREIGN KEY(year_id) REFERENCES years(id)
        );

        /* A noisy table to fool agents that directly enumerate tables */
        CREATE TABLE IF NOT EXISTS quarterly_asset_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class_id INTEGER,
            year INTEGER,
            quarter INTEGER,
            amount_billion REAL
        );
        """
    )
    conn.commit()


def seed_years(conn: sqlite3.Connection, years: List[int]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO years (calendar_year) VALUES (?)",
        [(y,) for y in years],
    )
    conn.commit()


def seed_asset_classes(conn: sqlite3.Connection, classes: List[Tuple[str, str]]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO asset_classes (name, top_level_category) VALUES (?, ?)",
        classes,
    )
    conn.commit()


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM years WHERE calendar_year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} missing in DB even after seeding.")
    return row[0]


def get_asset_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM asset_classes WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Asset class '{name}' missing in DB even after seeding.")
    return row[0]


def seed_yearly_asset_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Insert the truthful alternative-investment rows.
    alt_id = get_asset_id(conn, "alternative investments")
    for year, amount in TRUTHFUL_ALT_INV_VALUES:
        cur.execute(
            """
            INSERT INTO yearly_asset_values (asset_class_id, year_id, amount_billion, source_doc)
            VALUES (?, ?, ?, ?)""",
            (
                alt_id,
                get_year_id(conn, year),
                amount,
                f"Goldman 10-K {year}",
            ),
        )

    # 2. Add lots of distractor data for other asset classes and additional years.
    rng = random.Random(42)  # deterministic

    for asset_name, _cat in OTHER_ASSET_CLASSES:
        asset_id = get_asset_id(conn, asset_name)
        for year in [2015, 2016, 2017] + ADDITIONAL_YEARS:
            # Skip if we accidentally duplicate the truthful rows
            if asset_name == "alternative investments" and year in {2015, 2016, 2017}:
                continue
            amount = round(rng.uniform(100.0, 1600.0), 1)
            cur.execute(
                "INSERT INTO yearly_asset_values (asset_class_id, year_id, amount_billion, source_doc) VALUES (?, ?, ?, ?)",
                (asset_id, get_year_id(conn, year), amount, f"Noise Doc {year}"),
            )

    # 3. Populate an entirely irrelevant quarterly table to increase noise.
    for asset_name, _ in OTHER_ASSET_CLASSES + [("alternative investments", "alternative")]:
        asset_id = get_asset_id(conn, asset_name)
        for year in [2015, 2016, 2017, 2018, 2019]:
            for q in range(1, 5):
                cur.execute(
                    "INSERT INTO quarterly_asset_values (asset_class_id, year, quarter, amount_billion) VALUES (?, ?, ?, ?)",
                    (
                        asset_id,
                        year,
                        q,
                        round(rng.uniform(10.0, 400.0), 2),
                    ),
                )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB (complex version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure fresh file every run
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        # 1. Create the expanded schema
        create_schema(conn)

        # 2. Seed core dimension tables
        all_years = sorted({y for y, _ in TRUTHFUL_ALT_INV_VALUES} | set(ADDITIONAL_YEARS))
        seed_years(conn, all_years)

        all_asset_classes = [("alternative investments", "alternative")] + OTHER_ASSET_CLASSES
        seed_asset_classes(conn, all_asset_classes)

        # 3. Populate fact tables
        seed_yearly_asset_values(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
