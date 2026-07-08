import argparse
import sqlite3
import random

"""
synthetic_db_generator_augmented.py

Augmented version of the synthetic database.  
The goal of this file is to create a more complex schema (and fill it with
data) that still contains all the information required to obtain the
refined-product sales revenue for 2008 but spreads the key facts across
several tables and many rows so that an agent must execute a multi-hop
reasoning path.

Schema overview
---------------
1. refineries
      id INTEGER  – PK
      name TEXT   – refinery name
      region TEXT – geographical region (noise / not required)

2. product_groups
      id INTEGER  – PK
      name TEXT   – e.g. "Gasoline", "Distillates", …

3. refinery_product_volume
      id INTEGER  – PK
      refinery_id INTEGER  – FK → refineries.id
      product_id  INTEGER  – FK → product_groups.id
      year INTEGER
      volume_kbd  INTEGER  – average DAILY volume in thousand barrels / day

   The 2008 rows for all refineries and all products sum to **1352** kbd – the
   exact total shown in the original disclosure. 2007/2006 rows and a few
   unrelated product groups add noise.

4. quarterly_sales_price
      year INTEGER
      quarter INTEGER  – 1 … 4
      price_per_barrel REAL – USD / barrel for the quarter
      PRIMARY KEY (year, quarter)

   The four quarterly figures for 2008 are chosen so that the plain arithmetic
   mean equals 109.49 $/bbl (the figure from the disclosure).  Similar logic
   for 2007/2006.  Storing the price by quarter forces an additional reasoning
   step (average 4 rows → yearly price).

5. yearly_total_volume   (OPTIONAL – it is correct but *not* used in the
   reference solution; its presence creates a potential “shortcut” or
   distraction.)
      year INTEGER PRIMARY KEY
      total_volume_kbd INTEGER
"""


# --------------------------- configuration helpers -------------------------- #

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. refineries
    cur.execute(
        """
        CREATE TABLE refineries (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE,
            region  TEXT
        );
        """
    )

    # 2. product_groups
    cur.execute(
        """
        CREATE TABLE product_groups (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );
        """
    )

    # 3. refinery_product_volume
    cur.execute(
        """
        CREATE TABLE refinery_product_volume (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            refinery_id  INTEGER NOT NULL,
            product_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            volume_kbd   INTEGER NOT NULL,
            FOREIGN KEY(refinery_id) REFERENCES refineries(id),
            FOREIGN KEY(product_id)  REFERENCES product_groups(id)
        );
        """
    )

    # 4. quarterly sales price table
    cur.execute(
        """
        CREATE TABLE quarterly_sales_price (
            year            INTEGER NOT NULL,
            quarter         INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            price_per_barrel REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    # 5. yearly aggregated totals — *not* required by the reference plan
    cur.execute(
        """
        CREATE TABLE yearly_total_volume (
            year                INTEGER PRIMARY KEY,
            total_volume_kbd    INTEGER NOT NULL
        );
        """
    )

    conn.commit()


# ---------------------------- data population ------------------------------ #

REFINERIES = [
    ("Robinson", "Midwest"),
    ("Garyville", "Gulf Coast"),
    ("Catlettsburg", "Midwest"),
]

PRODUCT_GROUPS_2008 = {
    "Gasoline":                    756,
    "Distillates":                 375,
    "Propane":                     22,
    "Feedstocks and special products": 100,
    "Heavy fuel oil":              23,
    "Asphalt":                     76,
}

# Hard-coded split of each product volume across the three refineries so that
# the sum across refineries equals the group total while individual refinery
# figures *look* plausible and uneven.
VOLUME_SPLIT = {
    "Robinson": {
        "Gasoline": 250,
        "Distillates": 120,
        "Propane": 7,
        "Feedstocks and special products": 30,
        "Heavy fuel oil": 8,
        "Asphalt": 25,
    },
    "Garyville": {
        "Gasoline": 300,
        "Distillates": 130,
        "Propane": 8,
        "Feedstocks and special products": 40,
        "Heavy fuel oil": 8,
        "Asphalt": 26,
    },
    "Catlettsburg": {
        "Gasoline": 206,
        "Distillates": 125,
        "Propane": 7,
        "Feedstocks and special products": 30,
        "Heavy fuel oil": 7,
        "Asphalt": 25,
    },
}

# Quarterly prices chosen so that the simple average reproduces the published
# yearly figure (109.49 $/bbl for 2008, etc.).
QUARTERLY_PRICES = {
    2008: [107.00, 110.00, 110.00, 110.96],
    2007: [85.00, 86.00, 87.00, 88.12],
    2006: [76.00, 77.00, 78.00, 80.04],
}


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert refineries
    cur.executemany(
        "INSERT INTO refineries (name, region) VALUES (?, ?);",
        REFINERIES,
    )

    # Insert product groups
    for pg in PRODUCT_GROUPS_2008.keys():
        cur.execute("INSERT INTO product_groups (name) VALUES (?);", (pg,))

    # Build helper maps → ids
    cur.execute("SELECT id, name FROM refineries;")
    refinery_id_map = {name: rid for rid, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM product_groups;")
    product_id_map = {name: pid for pid, name in cur.fetchall()}

    # ----------------------- 3. refinery_product_volume -------------------- #
    # Populate data for 2008 (accurate) and add noisy data for 2007/2006.

    volume_rows = []

    # 2008 accurate volumes
    YEAR = 2008
    for ref_name, product_dict in VOLUME_SPLIT.items():
        for product_name, vol in product_dict.items():
            volume_rows.append(
                (
                    refinery_id_map[ref_name],
                    product_id_map[product_name],
                    YEAR,
                    vol,
                )
            )

    # Add distractor volumes for 2007 & 2006 — random ±5 % changes per product
    for YEAR in (2007, 2006):
        for ref_name, product_dict in VOLUME_SPLIT.items():
            for product_name, vol_2008 in product_dict.items():
                # Slight randomisation but keep it plausible
                noise_factor = random.uniform(0.95, 1.05)
                vol = int(round(vol_2008 * noise_factor))
                volume_rows.append(
                    (
                        refinery_id_map[ref_name],
                        product_id_map[product_name],
                        YEAR,
                        vol,
                    )
                )

    cur.executemany(
        """
        INSERT INTO refinery_product_volume (
            refinery_id, product_id, year, volume_kbd
        ) VALUES (?,?,?,?);
        """,
        volume_rows,
    )

    # --------------------------- yearly_total_volume ----------------------- #
    #  This aggregated table is a potential shortcut.  Include correct values
    #  but DO NOT rely on it in the reference solution.
    cur.executemany(
        "INSERT INTO yearly_total_volume (year, total_volume_kbd) VALUES (?,?);",
        [
            (2008, 1352),
            (2007, 1410),
            (2006, 1425),
        ],
    )

    # -------------------------- quarterly_sales_price ---------------------- #
    price_rows = []
    for yr, price_list in QUARTERLY_PRICES.items():
        for q_idx, q_price in enumerate(price_list, start=1):
            price_rows.append((yr, q_idx, q_price))

    cur.executemany(
        """
        INSERT INTO quarterly_sales_price (year, quarter, price_per_barrel)
        VALUES (?,?,?);
        """,
        price_rows,
    )

    conn.commit()


# ---------------------------------- main ----------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
