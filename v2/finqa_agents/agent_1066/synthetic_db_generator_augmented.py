import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an *augmented* SQLite database that models a richer subset of the
business described in the 10-K excerpt.  The schema is deliberately more
complex than the minimal version so that an agent has to reason through
several abstraction layers (products → yearly shipment records stored in
million-unit granularity → conversion to billions → application of the
YoY percentage decline).

Schema (v2 / augmented)
-----------------------
1. products
   ├ id            INTEGER  PRIMARY KEY
   ├ name          TEXT     UNIQUE              – human readable
   └ segment       TEXT                         – e.g. “Smokeable” / “Wine”

2. shipments_annual
   ├ id            INTEGER  PRIMARY KEY
   ├ product_id    INTEGER  FK → products.id
   ├ year          INTEGER
   └ units_million REAL                        – *million* units

3. shipments_quarterly   (pure noise w.r.t. the current task)
   ├ id            INTEGER  PRIMARY KEY
   ├ product_id    INTEGER  FK
   ├ year          INTEGER
   ├ quarter       INTEGER  (1-4)
   └ units_million REAL

4. yoy_pct_changes
   ├ id            INTEGER  PRIMARY KEY
   ├ product_id    INTEGER  FK
   ├ year          INTEGER                      – the *current* year
   └ pct_change    REAL                         – vs. prior year, signed

Only a *subset* of the rows are required to obtain the answer but lots of
irrelevant data is inserted to make the environment less trivial.
"""

###############################################################################
# Helper functions
###############################################################################


def _create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE products (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            segment TEXT NOT NULL
        );

        CREATE TABLE shipments_annual (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id    INTEGER NOT NULL REFERENCES products(id),
            year          INTEGER NOT NULL,
            units_million REAL    NOT NULL
        );

        -- purely distractive (unused by the golden solution)
        CREATE TABLE shipments_quarterly (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id    INTEGER NOT NULL REFERENCES products(id),
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            units_million REAL    NOT NULL
        );

        CREATE TABLE yoy_pct_changes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            year       INTEGER NOT NULL,   -- YoY change for this year
            pct_change REAL    NOT NULL    -- signed percentage
        );
        """
    )


def _insert_core_data(cur):
    """Insert the *essential* rows that enable a solver to obtain the
    authoritative answer (19.8).  Additional noise rows are added in a
    dedicated helper below.
    """

    # 1) products
    products = [
        ("cigarettes", "Smokeable"),
        ("cigars", "Smokeable"),
        ("smokeless", "Smokeless"),
        ("wine", "Wine"),
        ("e-vapor", "Innovative")
    ]
    cur.executemany("INSERT INTO products(name, segment) VALUES (?,?);", products)

    # Resolve product IDs we just created
    cur.execute("SELECT id, name FROM products;")
    product_id_by_name = {name: pid for pid, name in cur.fetchall()}

    cig_id = product_id_by_name["cigarettes"]

    # 2) annual shipments (million units)
    #    – cigarettes 2015 & 2016 (needed) plus lots of distractors
    shipments_needed = [
        # essential rows
        (cig_id, 2015, 126600.0),   # ~126.6 *billion*  ≈ 126 600 million
        (cig_id, 2016, 122900.0),   # 122.9 billion
    ]

    cur.executemany(
        "INSERT INTO shipments_annual(product_id, year, units_million) VALUES (?,?,?);",
        shipments_needed,
    )

    # 3) YoY % change for *cigarettes* 2016 (-2.5 %) + noise for other products
    cur.execute(
        "INSERT INTO yoy_pct_changes(product_id, year, pct_change) VALUES (?,?,?);",
        (cig_id, 2016, -2.5),
    )


def _insert_noise(cur):
    """Add plenty of irrelevant data so that direct single-step retrieval
    becomes harder for naive agents.  None of these rows are required for
    the golden solution but they look plausible and can mislead models
    that do not plan carefully.
    """

    # Fetch product ids
    cur.execute("SELECT id, name FROM products;")
    products = cur.fetchall()

    # 1) shipments_annual – add 2010-2022 data for each product except the
    #    already present cigarette rows for 2015/2016 (skip duplicates).
    for pid, name in products:
        for yr in range(2010, 2023):
            # Skip year/product combos we already inserted as core data
            if name == "cigarettes" and yr in (2015, 2016):
                continue
            # Generate a random but *reasonable* volume
            base = 5000 if name == "wine" else 45000  # wine is tiny
            noise = random.uniform(-0.15, 0.25)  # +/- 15-25 %
            units_million = round(base * (1 + noise) + (yr - 2010) * 500, 1)
            cur.execute(
                "INSERT INTO shipments_annual(product_id, year, units_million) VALUES (?,?,?);",
                (pid, yr, units_million),
            )

    # 2) yoy_pct_changes – fill with random percentages for distraction
    for pid, name in products:
        for yr in range(2011, 2023):  # YoY changes start one year after the first shipment year
            # Keep the authoritative -2.5 % for cigarettes/2016 as-is
            if name == "cigarettes" and yr == 2016:
                continue
            pct_change = round(random.uniform(-8.0, 10.0), 1)
            cur.execute(
                "INSERT INTO yoy_pct_changes(product_id, year, pct_change) VALUES (?,?,?);",
                (pid, yr, pct_change),
            )

    # 3) shipments_quarterly – wholly irrelevant but bloats the DB
    for pid, _ in products:
        for yr in range(2015, 2018):
            for q in range(1, 5):
                units_million = round(random.uniform(800, 40000), 1)
                cur.execute(
                    "INSERT INTO shipments_quarterly(product_id, year, quarter, units_million) VALUES (?,?,?,?);",
                    (pid, yr, q, units_million),
                )


###############################################################################
# Public entry-point
###############################################################################

def build_augmented_database(db_path: str):
    # Recreate from scratch for idempotency
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _insert_core_data(cur)
        _insert_noise(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be created",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
