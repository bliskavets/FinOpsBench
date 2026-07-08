import argparse
import os
import sqlite3
from pathlib import Path
from random import uniform, randint, choice

"""
Augmented synthetic DB generator for the PCA corrugated-products scenario.

Compared to the minimal version, we split the information over several
normalized tables and add additional, distracting products / years so the
agent has to traverse multiple hops (product ➜ unit ➜ yearly volume) to get
the relevant figures.
"""

# ---------------------------------------------------------------------------
# Helpers for random / noisy data that is *not* required to answer the query
# but makes the DB richer (and therefore the environment harder).
# ---------------------------------------------------------------------------

def _random_volume(base: float, jitter: float = 1.5) -> float:
    """Return *base* with a random ± jitter percent variation."""
    variation = base * (uniform(-jitter, jitter) / 100.0)
    return round(base + variation, 2)


def _populate_irrelevant_product_data(conn: sqlite3.Connection, product_id: int, unit_id: int):
    """Insert 2000-2006 random yearly volumes for a non-corrugated product."""
    rows = []
    base = uniform(5.0, 50.0)
    for yr in range(2000, 2007):
        rows.append((product_id, yr, _random_volume(base, 10.0), unit_id))
    conn.executemany(
        "INSERT INTO product_volumes(product_id, year, volume, unit_id) VALUES (?,?,?,?)",
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop if existing so reruns are idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS product_volumes;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS measurement_units;
        """
    )

    # measurement_units — holds textual representation so agents cannot cheat
    cur.execute(
        """
        CREATE TABLE measurement_units (
            unit_id     INTEGER PRIMARY KEY,
            unit_name   TEXT NOT NULL,      -- e.g. "billion square feet"
            multiplier  REAL NOT NULL       -- conversion multiplier to base unit (not used directly)
        )"""
    )

    # products master
    cur.execute(
        """
        CREATE TABLE products (
            product_id   INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category     TEXT
        )"""
    )

    # Yearly volume fact table
    cur.execute(
        """
        CREATE TABLE product_volumes (
            product_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            volume      REAL    NOT NULL,
            unit_id     INTEGER NOT NULL,
            PRIMARY KEY (product_id, year),
            FOREIGN KEY (product_id)  REFERENCES products(product_id),
            FOREIGN KEY (unit_id)     REFERENCES measurement_units(unit_id)
        )"""
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Populate data relevant to the answer *and* additional noise
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. measurement units
    units = [
        (1, "billion square feet", 1.0),
        (2, "million tons", 1.0),
        (3, "thousand units", 1.0),
    ]
    cur.executemany("INSERT INTO measurement_units VALUES (?,?,?)", units)

    # 2. products (include distractors)
    products = [
        (1, "Corrugated Products", "Packaging"),
        (2, "Containerboard", "Packaging"),
        (3, "Plastic Packaging", "Packaging"),
        (4, "Specialty Chemicals", "Industrial"),
    ]
    cur.executemany("INSERT INTO products VALUES (?,?,?)", products)

    # 3. Insert the *true* corrugated-products yearly volumes
    corrugated_rows = [
        (1, 2002, 26.0, 1),
        (1, 2003, 28.1, 1),
        (1, 2004, 29.9, 1),
        (1, 2005, 30.5, 1),  # extra irrelevant future year
    ]
    cur.executemany(
        "INSERT INTO product_volumes(product_id, year, volume, unit_id) VALUES (?,?,?,?)",
        corrugated_rows,
    )

    # 4. Add noisy data for the other products
    _populate_irrelevant_product_data(conn, product_id=2, unit_id=2)
    _populate_irrelevant_product_data(conn, product_id=3, unit_id=3)
    _populate_irrelevant_product_data(conn, product_id=4, unit_id=3)

    conn.commit()

# ---------------------------------------------------------------------------
# Main entry-point for CLI usage
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to write the generated SQLite DB to.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB so we always get a pristine file
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()