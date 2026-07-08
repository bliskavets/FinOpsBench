import sqlite3
import argparse
import os
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces a *richer* SQLite database than the minimal version used
in the first stages of the environment.  The goal is to introduce additional
schema layers, extra (irrelevant) rows and generally longer join‐paths while
keeping the Houston land / container-storage purchase queryable (and therefore
allowing the correct answer – 71.5 % – to remain discoverable).

Schema overview (▸ = foreign-key):

    regions
        ├─ region_id (PK)
        └─ region_name

    locations
        ├─ location_id (PK)
        ├─ city
        ├─ state
        └─ region_id ▸ regions

    purchases
        ├─ purchase_id (PK)
        ├─ location_id ▸ locations
        ├─ description
        └─ total_price_mn      -- *millions* of USD

    categories
        ├─ category_id (PK)
        ├─ category_name                   -- e.g. "in-service real estate assets"
        └─ category_group (optional)       -- e.g. " tangible", "intangibles" …

    purchase_allocations
        ├─ purchase_id ▸ purchases
        ├─ category_id ▸ categories
        └─ amount_mn                       -- allocation in *millions*

Additional rows / deals are inserted so that naïve agents may choose wrong
paths, yet they are fully consistent with the narrative excerpt that motivated
this benchmark.
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            region_id   INTEGER PRIMARY KEY,
            region_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS locations (
            location_id INTEGER PRIMARY KEY,
            city        TEXT NOT NULL,
            state       TEXT NOT NULL,
            region_id   INTEGER,
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchases (
            purchase_id    INTEGER PRIMARY KEY,
            location_id    INTEGER,
            description    TEXT,
            total_price_mn REAL NOT NULL,
            FOREIGN KEY (location_id) REFERENCES locations(location_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id    INTEGER PRIMARY KEY,
            category_name  TEXT NOT NULL UNIQUE,
            category_group TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_allocations (
            purchase_id INTEGER,
            category_id INTEGER,
            amount_mn   REAL NOT NULL,
            FOREIGN KEY (purchase_id) REFERENCES purchases(purchase_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    conn.commit()


def _insert_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    cur.executemany(sql, rows)


def populate_reference_tables(conn: sqlite3.Connection):
    """Insert reference data (regions & categories)."""
    cur = conn.cursor()

    regions = [
        (1, "South"),
        (2, "Mid-Atlantic"),
        (3, "Midwest"),
        (4, "West"),
    ]
    _insert_many(cur, "INSERT INTO regions(region_id, region_name) VALUES ( ?, ? );", regions)

    categories = [
        (1, "in-service real estate assets", "tangible"),
        (2, "undeveloped land and container storage facility", "tangible"),
        (3, "lease related intangible assets", "intangible"),
        (4, "working capital related assets and liabilities", "current"),
        # Distractor / not needed for the Houston answer
        (5, "goodwill", "intangible"),
        (6, "operating rental properties", "tangible"),
        (7, "other assets", "current"),
        (8, "debt assumed", "liability"),
    ]
    _insert_many(cur, "INSERT INTO categories(category_id, category_name, category_group) VALUES ( ?, ?, ? );", categories)
    conn.commit()


def populate_locations(conn: sqlite3.Connection):
    cur = conn.cursor()

    locations = [
        (1, "Houston", "TX", 1),
        (2, "Washington", "DC", 2),
        (3, "Savannah", "GA", 1),
        (4, "Indianapolis", "IN", 3),  # Bremner healthcare headquarters placeholder
    ]
    _insert_many(cur, "INSERT INTO locations(location_id, city, state, region_id) VALUES ( ?, ?, ?, ? );", locations)
    conn.commit()


def populate_purchases_and_allocations(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------- Houston deal (target) --------------------------
    houston_purchase_id = 1
    cur.execute(
        """
        INSERT INTO purchases(purchase_id, location_id, description, total_price_mn)
        VALUES ( ?, ?, ?, ? );
        """,
        (
            houston_purchase_id,
            1,  # Houston location_id
            "161 acres undeveloped land & 12-acre container storage facility",  # condensed desc
            89.7,
        ),
    )

    allocations_houston = [
        (houston_purchase_id, 1, 64.1),  # in-service real estate assets
        (houston_purchase_id, 2, 20.0),  # land & storage facility
        (houston_purchase_id, 3, 5.4),   # lease related intangible assets
        (houston_purchase_id, 4, 0.2),   # working capital … (balancing remainder)
    ]
    _insert_many(cur, "INSERT INTO purchase_allocations(purchase_id, category_id, amount_mn) VALUES (?,?,?);", allocations_houston)

    # ------------------- Mark Winkler portfolio (distractor) ------------
    winkler_id = 2
    cur.execute(
        "INSERT INTO purchases(purchase_id, location_id, description, total_price_mn) VALUES(?,?,?,?);",
        (
            winkler_id,
            2,  # Washington DC metro
            "32 suburban office & light industrial properties + land (Mark Winkler portfolio)",
            867.6,
        ),
    )
    allocations_winkler = [
        (winkler_id, 6, 602.011),  # operating rental properties
        (winkler_id, 2, 154.3),    # undeveloped land
        (winkler_id, 7, 10.478),   # other assets
        (winkler_id, 3, 86.047),   # lease related intangibles
        (winkler_id, 5, 14.722),   # goodwill
        (winkler_id, 8, -148.527), # debt assumed (negative value)
    ]
    _insert_many(cur, "INSERT INTO purchase_allocations(purchase_id, category_id, amount_mn) VALUES (?,?,?);", allocations_winkler)

    # ------------------- Savannah industrial (distractor) ---------------
    savannah_id = 3
    cur.execute(
        "INSERT INTO purchases(purchase_id, location_id, description, total_price_mn) VALUES(?,?,?,?);",
        (
            savannah_id,
            3,  # Savannah GA
            "18 industrial buildings & 60 acres of land (Savannah portfolio)",
            196.2,
        ),
    )
    allocations_savannah = [
        (savannah_id, 6, 170.3),
        (savannah_id, 2, 21.5),
        (savannah_id, 3, 4.4),
    ]
    _insert_many(cur, "INSERT INTO purchase_allocations(purchase_id, category_id, amount_mn) VALUES (?,?,?);", allocations_savannah)

    # ------------------- Bremner healthcare (distractor / service firm) --
    bremner_id = 4
    cur.execute(
        "INSERT INTO purchases(purchase_id, location_id, description, total_price_mn) VALUES(?,?,?,?);",
        (
            bremner_id,
            4,  # Indianapolis IN
            "Acquisition of Bremner Healthcare real estate development firm",
            47.1,
        ),
    )
    allocations_bremner = [
        (bremner_id, 5, 39.0),  # goodwill
        (bremner_id, 7, 8.1),  # other assets – simplifying assumption
    ]
    _insert_many(cur, "INSERT INTO purchase_allocations(purchase_id, category_id, amount_mn) VALUES (?,?,?);", allocations_bremner)

    conn.commit()

# -----------------------------------------------------------------------------
# Entrypoint
# -----------------------------------------------------------------------------

def generate_db(db_path: str):
    # Ensure folder exists & start fresh
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_locations(conn)
        populate_purchases_and_allocations(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"[synthetic_db_generator_augmented] Database created at {args.output}")


if __name__ == "__main__":
    main()
