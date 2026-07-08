import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a **richer** SQLite database than the minimal version.  
The goal is to keep the information necessary to answer the target
question while surrounding it with additional – irrelevant – data so that an
agent must navigate a more complex schema.

Schema (v2 – augmented)
=======================
asset_categories
    id                INTEGER PRIMARY KEY
    name              TEXT UNIQUE               -- e.g. "Level 3", "Equity", ...

yearly_balances
    category_id       INTEGER                   -- FK -> asset_categories.id
    year              INTEGER
    balance_millions  REAL                      -- closing balance (USD millions)
    PRIMARY KEY (category_id, year)

category_metadata   (pure noise for the agent)
    category_id       INTEGER PRIMARY KEY       -- FK -> asset_categories.id
    inception_year    INTEGER
    is_active         INTEGER                   -- 1/0 flag
    notes             TEXT

Several additional categories & years are inserted to act as distractors.  
The *true* data needed for the answer are:
    category  = "Level 3"
    year 2009 = 51.0
    year 2010 = 58.0
Everything else is random-looking synthetic information.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur):
    cur.execute(
        """
        CREATE TABLE asset_categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_balances (
            category_id      INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            balance_millions REAL    NOT NULL,
            PRIMARY KEY (category_id, year),
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE category_metadata (
            category_id   INTEGER PRIMARY KEY,
            inception_year INTEGER,
            is_active      INTEGER,
            notes          TEXT,
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );
        """
    )


def _insert_categories(cur):
    categories = [
        "Fixed-Income", "Equity", "Level 1", "Level 2", "Level 3",
        "Hedge Funds", "Other Securities", "Private Equity", "Real Estate"
    ]
    cur.executemany("INSERT INTO asset_categories(name) VALUES (?);", [(c,) for c in categories])

    # return a mapping name -> id for convenience
    cur.execute("SELECT id, name FROM asset_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def _populate_yearly_balances(cur, cat_map):
    random.seed(42)  # deterministic noise
    years = range(2008, 2014)

    # True values for Level 3 (we include more years than needed)
    level3_vals = {
        2008: 45.0,
        2009: 51.0,   # important
        2010: 58.0,   # important
        2011: 90.0,
        2012: 96.0,
        2013: 102.0,
    }

    inserts = []
    for year in years:
        # Insert the real Level 3 record
        if year in level3_vals:
            inserts.append((cat_map["Level 3"], year, level3_vals[year]))

        # Insert distractor data for every other category
        for name, cid in cat_map.items():
            if name == "Level 3":
                continue
            val = random.uniform(25.0, 250.0)  # synthetic number
            inserts.append((cid, year, round(val, 2)))

    cur.executemany(
        "INSERT INTO yearly_balances(category_id, year, balance_millions) VALUES (?,?,?);",
        inserts,
    )


def _populate_metadata(cur, cat_map):
    for name, cid in cat_map.items():
        inception = random.randint(1990, 2007)
        is_active = 1 if name != "Level 1" else 0  # arbitrary rule
        notes = f"Synthetic metadata record for {name}."
        cur.execute(
            "INSERT INTO category_metadata(category_id, inception_year, is_active, notes) VALUES (?,?,?,?);",
            (cid, inception, is_active, notes),
        )


# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_database(path: Path):
    if path.exists():
        path.unlink()  # start fresh each time
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    cat_map = _insert_categories(cur)
    _populate_yearly_balances(cur, cat_map)
    _populate_metadata(cur, cat_map)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (complex schema)")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    build_database(Path(args.output))