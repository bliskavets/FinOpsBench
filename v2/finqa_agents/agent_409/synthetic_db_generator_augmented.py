import argparse
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an AUGMENTED version of the synthetic finance SQLite database.  
The schema is intentionally richer and more relational than the one used in
`synthetic_db_generator.py` to make the reasoning path longer and introduce
potential distractions for an agent.

Schema Overview
---------------
1. categories
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   name          TEXT UNIQUE                 -- e.g. "asset allocation and balanced"
   product_group TEXT                        -- informational noise
   risk_profile  TEXT                        -- informational noise
   region        TEXT                        -- informational noise

2. metrics
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   category_id   INTEGER                     -- FK -> categories.id
   year          INTEGER                     -- calendar year of the metric
   metric_type   TEXT                        -- e.g. "market_change", "fx_impact", "net_inflows"
   value         INTEGER                     -- value in millions (can be negative)

   UNIQUE(category_id, year, metric_type)

Only two metric types (``market_change`` and ``fx_impact``) for the year 2015 are
required to answer the target question, but we deliberately insert:
* Other metric types ("net_inflows", "acquisition")
* Multiple years (2014 and 2016)
* Irrelevant categories ("global equities", "commodities", etc.)

All of these additions serve to increase the search space for an automated
agent while keeping the answer accessible in a few structured hops.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing tables (if any) to ensure idempotency when re-running the script.
    cur.execute("DROP TABLE IF EXISTS metrics;")
    cur.execute("DROP TABLE IF EXISTS categories;")
    conn.commit()

    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            product_group TEXT,
            risk_profile TEXT,
            region TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER,
            year INTEGER,
            metric_type TEXT,
            value INTEGER,
            UNIQUE(category_id, year, metric_type),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    # Indexes to speed up look-ups by metric_type / year.
    cur.execute("CREATE INDEX idx_metrics_cat_year_type ON metrics(category_id, year, metric_type);")
    conn.commit()


def populate_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert category rows and return a mapping {category_name: category_id}."""
    cur = conn.cursor()

    categories: List[Tuple[str, str, str, str]] = [
        ("asset allocation and balanced", "multi-asset", "medium", "global"),
        ("target date/risk", "multi-asset", "medium", "global"),
        ("fiduciary", "multi-asset", "low", "us"),
        ("futureadvisor", "advisory", "low", "us"),
        ("multi-asset", "multi-asset", "high", "global"),
        # Irrelevant / distractor categories
        ("global equities", "equity", "high", "global"),
        ("commodities", "alternatives", "high", "global"),
    ]

    cur.executemany(
        """INSERT INTO categories (name, product_group, risk_profile, region)
               VALUES (?, ?, ?, ?);""",
        categories,
    )
    conn.commit()

    # Build mapping
    cur.execute("SELECT id, name FROM categories;")
    id_map = {name: cid for cid, name in cur.fetchall()}
    return id_map


def populate_metrics(conn: sqlite3.Connection, cat_id: Dict[str, int]) -> None:
    """Insert metric rows for multiple years, types and categories."""
    cur = conn.cursor()

    rows: List[Tuple[int, int, str, int]] = []

    # Helper to add many metric types with dummy data for noise
    def add_noise_metrics(category: str, year: int):
        cid = cat_id[category]
        rows.extend([
            (cid, year, "net_inflows", 1000 * ((year % 2) - 1)),  # random +/-
            (cid, year, "acquisition", 0),
        ])

    # Insert REAL data for 2015 (required for the answer)
    rows.extend([
        # ------------- asset allocation and balanced -------------
        (cat_id["asset allocation and balanced"], 2015, "market_change", -6731),
        (cat_id["asset allocation and balanced"], 2015, "fx_impact", -3391),
        # ------------- other categories (values from scenario) -------------
        (cat_id["target date/risk"], 2015, "market_change", -1308),
        (cat_id["target date/risk"], 2015, "fx_impact", -1857),
        (cat_id["fiduciary"], 2015, "market_change", 627),
        (cat_id["fiduciary"], 2015, "fx_impact", -6373),
        (cat_id["futureadvisor"], 2015, "market_change", -1),
        (cat_id["futureadvisor"], 2015, "fx_impact", 0),  # treated as 0
        (cat_id["multi-asset"], 2015, "market_change", -7413),
        (cat_id["multi-asset"], 2015, "fx_impact", -11621),
    ])

    # Add distractor metrics for 2014 and 2016 (random numbers)
    import random

    for category in cat_id.keys():
        for year in (2014, 2016):
            rows.append((cat_id[category], year, "market_change", random.randint(-8000, 8000)))
            rows.append((cat_id[category], year, "fx_impact", random.randint(-8000, 8000)))
            add_noise_metrics(category, year)

    # Add noise metrics for 2015 as well (non-essential types)
    for category in cat_id.keys():
        add_noise_metrics(category, 2015)

    cur.executemany(
        """INSERT OR REPLACE INTO metrics (category_id, year, metric_type, value)
               VALUES (?, ?, ?, ?);""",
        rows,
    )
    conn.commit()


def generate_db(path: str = "synthetic_finance.db") -> None:
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        id_map = populate_categories(conn)
        populate_metrics(conn, id_map)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
