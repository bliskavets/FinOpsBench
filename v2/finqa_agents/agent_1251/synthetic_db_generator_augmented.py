import argparse
import sqlite3
from typing import List, Tuple

"""
-------------------------------------------------------------------------------
Synthetic Database Generator (AUGMENTED VERSION)
-------------------------------------------------------------------------------
This version builds a richer relational schema than the minimal one used in the
non-augmented environment.  The goal is to introduce additional (distracting)
information and a multi-table layout so that an agent needs to reason through
more hops to find the relevant figures for the task.
-------------------------------------------------------------------------------
Schema overview
---------------
1. categories
   id   INTEGER  PK
   name TEXT     UNIQUE NOT NULL   – e.g. "switching centers", "call center"

2. metrics
   id           INTEGER  PK
   category_id  INTEGER  FK → categories(id)
   year         INTEGER  – e.g. 2015, 2016 …
   metric_name  TEXT     – e.g. "size_sqft", "approximate_number"
   metric_value REAL
   (category_id, year, metric_name) is expected to be unique in practice.

Only a subset of the rows below is actually required to answer the target
question, but several extra rows/years are inserted to add noise.
-------------------------------------------------------------------------------
"""

###############################################################################
# Synthetic data to populate the augmented DB
###############################################################################

CATEGORIES: List[str] = [
    "switching centers",
    "call center",
    "data centers",
    "warehouses",
    "cell sites",
    "retail locations",
    "corporate offices",
    "regional offices",
]

# (category_name, year, metric_name, metric_value)
METRICS: List[Tuple[str, int, str, float]] = [
    # ----------------------  SWITCHING CENTERS  ----------------------------
    ("switching centers", 2015, "size_sqft", 1_380_000),
    ("switching centers", 2016, "size_sqft", 1_400_000),  # ← RELEVANT
    ("switching centers", 2015, "approximate_number", 56),
    ("switching centers", 2016, "approximate_number", 57),

    # ----------------------  CALL CENTER  ----------------------------------
    ("call center", 2015, "size_sqft", 1_250_000),
    ("call center", 2016, "size_sqft", 1_300_000),        # ← RELEVANT
    ("call center", 2015, "approximate_number", 15),
    ("call center", 2016, "approximate_number", 16),

    # ----------------------  DATA CENTERS  ---------------------------------
    ("data centers", 2015, "size_sqft", 580_000),
    ("data centers", 2016, "size_sqft", 600_000),
    ("data centers", 2016, "approximate_number", 8),

    # ----------------------  WAREHOUSES  -----------------------------------
    ("warehouses", 2016, "size_sqft", 500_000),
    ("warehouses", 2016, "approximate_number", 16),

    # ----------------------  CELL SITES  -----------------------------------
    ("cell sites", 2016, "approximate_number", 60_000),

    # ----------------------  RETAIL LOCATIONS  -----------------------------
    ("retail locations", 2016, "approximate_number", 2_000),

    # ----------------------  CORPORATE OFFICES  ----------------------------
    ("corporate offices", 2016, "size_sqft", 950_000),

    # ----------------------  REGIONAL OFFICES  -----------------------------
    ("regional offices", 2016, "size_sqft", 1_200_000),
]

###############################################################################
# Helper functions
###############################################################################

def build_schema(conn: sqlite3.Connection) -> None:
    """Creates the augmented relational schema."""
    cur = conn.cursor()

    # Enable foreign-key enforcement
    cur.execute("PRAGMA foreign_keys=ON;")

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            metric_name  TEXT    NOT NULL,
            metric_value REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Inserts the synthetic rows into the newly created schema."""
    cur = conn.cursor()

    # Insert categories and capture their generated IDs
    category_name_to_id = {}
    for name in CATEGORIES:
        cur.execute("INSERT OR IGNORE INTO categories (name) VALUES (?);", (name,))
        # Fetch the (possibly existing) id
        cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
        category_id = cur.fetchone()[0]
        category_name_to_id[name] = category_id

    # Insert metrics
    metric_rows = [
        (
            category_name_to_id[cat_name],  # FK id
            year,
            metric_name,
            metric_value,
        )
        for cat_name, year, metric_name, metric_value in METRICS
    ]

    cur.executemany(
        """
        INSERT INTO metrics (category_id, year, metric_name, metric_value)
        VALUES (?, ?, ?, ?);
        """,
        metric_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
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
