import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an *augmented* SQLite database that is intentionally richer and more
noisy than the minimal version.  The schema is normalised and contains several
related tables.  Only a subset of the rows are required to answer the target
question, but many additional records are inserted to increase the complexity
of the search space.

Schema
======
sectors(id, name)
products(id, name, sector_id)
metrics(id, name, unit)
yearly_data(id, product_id, year, metric_id, value)

For the purposes of the task, the value of interest is the **sales** metric (in
billions of USD) for the product
"Printing Papers and Graphic Arts Supplies and Equipment" in years 2008 and
2009.  These are set to **5.2** and **4.1** respectively, matching the
scenario.

Many other decoy rows are generated so that agents must navigate the schema
properly instead of guessing.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data used to populate the database
# ---------------------------------------------------------------------------
SECTORS = [
    "Printing & Graphics",
    "Consumer Packaging",
    "Industrial Chemicals",
    "Facility Supplies",
    "Logistics",
]

PRODUCTS = [
    # (name, sector_name)
    ("Printing Papers and Graphic Arts Supplies and Equipment", "Printing & Graphics"),  # <- target product
    ("Packaging Products", "Consumer Packaging"),
    ("Industrial Solvents", "Industrial Chemicals"),
    ("Bleached Board", "Consumer Packaging"),
    ("Cleaning Solutions", "Facility Supplies"),
    ("Inkjet Cartridges", "Printing & Graphics"),
]

METRICS = [
    ("sales", "billion_usd"),
    ("operating_profit", "million_usd"),
    ("cost_of_goods_sold", "million_usd"),
]

YEARS = list(range(2006, 2012))  # populate six years of data for noise

# Concrete values for the *target* product & metric
TARGET_SALES = {
    2007: 4.7,
    2008: 5.2,
    2009: 4.1,
}


def create_schema(cur: sqlite3.Cursor):
    """Create all tables with appropriate constraints."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE sectors (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE products (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            sector_id  INTEGER NOT NULL,
            FOREIGN KEY (sector_id) REFERENCES sectors(id)
        );

        CREATE TABLE metrics (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL,
            unit  TEXT NOT NULL
        );

        CREATE TABLE yearly_data (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id),
            UNIQUE(product_id, year, metric_id)
        );
        """
    )


def insert_reference(cur: sqlite3.Cursor, table: str, columns: List[str], rows: List[Tuple]):
    """Generic helper to perform bulk inserts."""
    cols = ",".join(columns)
    placeholders = ",".join(["?"] * len(columns))
    cur.executemany(
        f"INSERT INTO {table} ({cols}) VALUES ({placeholders});",
        rows,
    )


# ---------------------------------------------------------------------------
# Main DB construction routine
# ---------------------------------------------------------------------------

def build_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. schema
    create_schema(cur)

    # 2. sectors
    insert_reference(cur, "sectors", ["name"], [(s,) for s in SECTORS])

    # Fetch sector ids for FK resolution
    cur.execute("SELECT id, name FROM sectors")
    sector_id_map = {name: sid for sid, name in cur.fetchall()}

    # 3. products
    product_rows = [(name, sector_id_map[sector]) for name, sector in PRODUCTS]
    insert_reference(cur, "products", ["name", "sector_id"], product_rows)

    # Fetch product ids
    cur.execute("SELECT id, name FROM products")
    product_id_map = {name: pid for pid, name in cur.fetchall()}

    # 4. metrics
    insert_reference(cur, "metrics", ["name", "unit"], METRICS)
    cur.execute("SELECT id, name FROM metrics")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    # 5. yearly data – populate lots of noise as well as the target rows
    yearly_rows = []
    rnd = random.Random(42)

    for prod_name in product_id_map.keys():
        pid = product_id_map[prod_name]
        for metric_name in metric_id_map.keys():
            mid = metric_id_map[metric_name]

            for yr in YEARS:
                # Target sales rows use canonical values
                if (
                    prod_name == "Printing Papers and Graphic Arts Supplies and Equipment"
                    and metric_name == "sales"
                    and yr in TARGET_SALES
                ):
                    val = TARGET_SALES[yr]
                else:
                    # Generate plausible but irrelevant numbers
                    base = rnd.uniform(0.5, 9.0) if metric_name == "sales" else rnd.uniform(-100, 500)
                    fluct = rnd.uniform(-0.5, 0.5) * (yr - 2006)
                    val = round(base + fluct, 2)

                yearly_rows.append((pid, yr, mid, val))

    insert_reference(cur, "yearly_data", ["product_id", "year", "metric_id", "value"], yearly_rows)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the augmented SQLite DB should be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
