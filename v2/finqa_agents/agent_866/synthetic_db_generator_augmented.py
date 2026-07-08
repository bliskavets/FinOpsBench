import argparse
import os
import sqlite3
from datetime import datetime
import random

"""
This *augmented* database generator purposefully creates a richer schema and
significantly more data than the minimal generator.  It introduces multiple
related tables (categories, components, yearly AUM snapshots, and roll-up
category totals).  The information required to answer the original question is
still present, but it is now embedded inside a denser dataset so that an agent
has to navigate indirections to recover it.

Schema overview
---------------
1. categories
   category_id INTEGER  PRIMARY KEY
   category_name TEXT   (e.g. "Multi-Asset", "Equity", "Fixed Income")

2. components
   component_id INTEGER  PRIMARY KEY
   component_name TEXT         – e.g. "Asset Allocation and Balanced"
   category_id   INTEGER FK → categories.category_id

3. aum_values  – granular yearly AUM values for *individual* components
   id             INTEGER PRIMARY KEY
   component_id   INTEGER FK → components.component_id
   year           INTEGER
   value_millions INTEGER

4. category_totals – yearly roll-up totals per category (e.g. total multi-asset)
   id             INTEGER PRIMARY KEY
   category_id    INTEGER FK → categories.category_id
   year           INTEGER
   total_value_millions INTEGER

The augmented generator populates the tables with realistic-looking (but fully
synthetic) data for 2012-2022.  Only a subset is relevant to the target answer
(component "Asset Allocation and Balanced" in 2014 and the total Multi-Asset
value for the same year) but the rest serves as distractors.
"""

def ensure_fresh_db(path: str):
    """Delete the file if it exists so subsequent runs are deterministic."""
    if os.path.exists(path):
        os.remove(path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE components (
            component_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name TEXT NOT NULL UNIQUE,
            category_id    INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE aum_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id    INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            value_millions  INTEGER NOT NULL,
            FOREIGN KEY (component_id) REFERENCES components(component_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE category_totals (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id             INTEGER NOT NULL,
            year                    INTEGER NOT NULL,
            total_value_millions    INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        )
        """
    )

    conn.commit()


def seed_reference_data(conn: sqlite3.Connection):
    """Insert categories and components, including lots of distractors."""
    cur = conn.cursor()

    categories = [
        "Multi-Asset",  # category_id will be 1
        "Equity",
        "Fixed Income",
        "Alternatives",
    ]
    cur.executemany("INSERT INTO categories (category_name) VALUES (?)", [(c,) for c in categories])

    # Map names to IDs for convenience
    cur.execute("SELECT category_id, category_name FROM categories")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # Core component (needed for the answer) + many irrelevant ones
    components = [
        ("Asset Allocation and Balanced", cat_map["Multi-Asset"]),  # critical
        ("Target Date/Risk", cat_map["Multi-Asset"]),
        ("Fiduciary", cat_map["Multi-Asset"]),
        # Add a handful of equity/fixed-income/etc. to increase noise
        ("Global Equity Index", cat_map["Equity"]),
        ("Scientific Active Equity", cat_map["Equity"]),
        ("US Total Return Bond", cat_map["Fixed Income"]),
        ("Global Opportunities Credit", cat_map["Fixed Income"]),
        ("Real Estate Core Fund", cat_map["Alternatives"]),
        ("Infrastructure Income", cat_map["Alternatives"]),
    ]

    cur.executemany(
        "INSERT INTO components (component_name, category_id) VALUES (?, ?)",
        components,
    )

    conn.commit()


def synthetic_value(base: int, year_offset: int, volatility: float = 0.08):
    """Return a pseudo-random but reproducible AUM figure around a trend line."""
    rng = random.Random(hash((base, year_offset)))  # deterministic per input combination
    variation_factor = 1 + rng.uniform(-volatility, volatility)
    return int(base * (1 + 0.05 * year_offset) * variation_factor)


def seed_aum_data(conn: sqlite3.Connection):
    """Populate aum_values and category_totals for years 2012-2022."""
    cur = conn.cursor()

    # Grab component & category IDs
    cur.execute("SELECT component_id, component_name, category_id FROM components")
    comp_rows = cur.fetchall()

    comp_map = {name: (cid, cat_id) for cid, name, cat_id in comp_rows}
    category_ids = set(cat_id for _, _, cat_id in comp_rows)

    years = list(range(2012, 2023))

    # --- Insert granular component values --- #
    component_inserts = []
    for year in years:
        offset = year - 2012
        for comp_name, (comp_id, _) in comp_map.items():
            if comp_name == "Asset Allocation and Balanced":
                # Anchor baseline around 160k in 2012 to match 2014 = 183,032
                base_val = 160_000
                val = synthetic_value(base_val, offset, volatility=0.03)
                # Overwrite 2014 with exact figure so that answer remains precise
                if year == 2014:
                    val = 183_032
            elif comp_name == "Target Date/Risk":
                base_val = 95_000
                val = synthetic_value(base_val, offset, volatility=0.04)
                if year == 2014:
                    val = 128_611
            elif comp_name == "Fiduciary":
                base_val = 50_000
                val = synthetic_value(base_val, offset, volatility=0.06)
                if year == 2014:
                    val = 66_194
            else:
                # Distractor components with arbitrary baselines
                base_val = 70_000 + (comp_id * 11_000)
                val = synthetic_value(base_val, offset)

            component_inserts.append((comp_id, year, val))

    cur.executemany(
        "INSERT INTO aum_values (component_id, year, value_millions) VALUES (?,?,?)",
        component_inserts,
    )

    # --- Insert category totals (roll-ups) --- #
    for year in years:
        for cat_id in category_ids:
            # Fetch the sum of component AUM for that category & year
            cur.execute(
                """
                SELECT SUM(value_millions)
                FROM aum_values av
                JOIN components c ON c.component_id = av.component_id
                WHERE av.year = ? AND c.category_id = ?
                """,
                (year, cat_id),
            )
            total_val = cur.fetchone()[0] or 0

            # For Multi-Asset category in 2014 overwrite with exact figure 377,837
            cur.execute("SELECT category_name FROM categories WHERE category_id = ?", (cat_id,))
            cat_name = cur.fetchone()[0]
            if cat_name == "Multi-Asset" and year == 2014:
                total_val = 377_837

            cur.execute(
                "INSERT INTO category_totals (category_id, year, total_value_millions) VALUES (?,?,?)",
                (cat_id, year, total_val),
            )

    conn.commit()


def build_database(db_path: str):
    ensure_fresh_db(db_path)
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    seed_reference_data(conn)
    seed_aum_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with richer schema & distractions."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored"
    )
    args = parser.parse_args()

    t_start = datetime.now()
    build_database(args.output)
    duration = (datetime.now() - t_start).total_seconds()
    print(f"Augmented synthetic database written to {args.output} in {duration:.2f}s")


if __name__ == "__main__":
    main()
