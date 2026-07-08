import argparse
import os
import random
import sqlite3

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an augmented (hard-mode) SQLite database for the stock-compensation
scenario.  The schema is intentionally more complex than in the minimal
version so that an agent must reason over multiple tables and potentially
misleading / irrelevant rows.

Schema
======
1. categories
    id          INTEGER  PRIMARY KEY AUTOINCREMENT
    name        TEXT     UNIQUE NOT NULL          -- e.g. "rsus", "stock options"

2. fiscal_years
    id          INTEGER  PRIMARY KEY AUTOINCREMENT
    year        INTEGER  UNIQUE NOT NULL          -- calendar year (2006 … 2012)

3. regions
    id          INTEGER  PRIMARY KEY AUTOINCREMENT
    name        TEXT     UNIQUE NOT NULL          -- "North America", etc.

4. compensation_entries
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    category_id     INTEGER NOT NULL  REFERENCES categories(id)
    year_id         INTEGER NOT NULL  REFERENCES fiscal_years(id)
    region_id       INTEGER NOT NULL  REFERENCES regions(id)
    amount_million  INTEGER NOT NULL  -- amount for (category, year, region)

Design notes
------------
*  Data are stored at a (category, year, region) granularity; thus, to
   obtain the total RSU amount for 2008 the agent must SUM across the
   three regions.
*  True values required to answer the benchmark question:
       RSU 2007 total  = 109
       RSU 2008 total  = 132
  are distributed across the 3 regions (North America, EMEA, APAC).
*  Additional noisy years (2006, 2010, 2011, 2012) and categories are
   inserted to increase the search space.
"""

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def split_amount(total: int, n_parts: int) -> list:
    """Deterministically split *total* into *n_parts* pseudo-random integers."""
    # Simple reproducible split using seeded RNG so CI runs are stable
    rng = random.Random(total * n_parts)  # deterministic seed
    cuts = sorted([0] + [rng.randint(0, total) for _ in range(n_parts - 1)] + [total])
    parts = [cuts[i + 1] - cuts[i] for i in range(n_parts)]
    # Guard against any zero-value part by nudging
    for idx, val in enumerate(parts):
        if val == 0:
            parts[idx] = 1
            parts[(idx + 1) % n_parts] -= 1
    # Correct rounding issues
    diff = total - sum(parts)
    parts[0] += diff
    return parts


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(path: str):
    if os.path.exists(path):
        os.remove(path)

    con = sqlite3.connect(path)
    cur = con.cursor()

    # Enable FK for SQLite < 3.42
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------ schema ------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE compensation_entries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            region_id       INTEGER NOT NULL,
            amount_million  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (year_id)     REFERENCES fiscal_years(id),
            FOREIGN KEY (region_id)   REFERENCES regions(id)
        );
        """
    )

    # ------------------ static data ------------------
    categories = [
        "rsus",
        "performance plans",
        "stock options",
        "employee stock purchase plans",
        "phantom shares",                  # noise category
        "cash bonuses"                     # noise category
    ]

    years = list(range(2006, 2013))  # include irrelevant years
    regions = ["North America", "EMEA", "APAC"]

    cur.executemany("INSERT INTO categories(name) VALUES (?);", [(c,) for c in categories])
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?);",  [(y,) for y in years])
    cur.executemany("INSERT INTO regions(name) VALUES (?);",      [(r,) for r in regions])

    # Helper maps
    cur.execute("SELECT id, name FROM categories;")
    CAT_ID = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM fiscal_years;")
    YEAR_ID = {yr: yid for yid, yr in cur.fetchall()}

    cur.execute("SELECT id, name FROM regions;")
    REGION_ID = {name: rid for rid, name in cur.fetchall()}

    # ------------------ critical ground-truth entries ------------------
    critical_rsu = {
        2007: 109,
        2008: 132,
        2009: 124,
    }

    for year, total in critical_rsu.items():
        parts = split_amount(total, len(regions))
        for region_name, part in zip(regions, parts):
            cur.execute(
                """
                INSERT INTO compensation_entries(category_id, year_id, region_id, amount_million)
                VALUES (?, ?, ?, ?);
                """,
                (CAT_ID["rsus"], YEAR_ID[year], REGION_ID[region_name], part),
            )

    # ------------------ noisy / filler data ------------------
    rng = random.Random(42)
    for cat in categories:
        for year in years:
            # Skip the years we already populated for RSUs to avoid duplicates
            if cat == "rsus" and year in critical_rsu:
                continue
            for region_name in regions:
                amt = rng.randint(10, 250)
                cur.execute(
                    "INSERT INTO compensation_entries(category_id, year_id, region_id, amount_million) VALUES (?, ?, ?, ?);",
                    (CAT_ID[cat], YEAR_ID[year], REGION_ID[region_name], amt),
                )

    con.commit()
    con.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to be generated",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
