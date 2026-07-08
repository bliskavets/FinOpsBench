import argparse
import sqlite3
import os
import random
from typing import List, Tuple

"""
This augmented DB generator purposefully makes the data model richer and noisier
than the minimal schema used in the first stage.  
The key numbers necessary to solve the task are still present but are now
reachable only after joining several tables.  
Irrelevant rows are also inserted to mis-lead naive querying strategies.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def _ensure_dir(path: str):
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)


def _create_base_tables(cur: sqlite3.Cursor):
    """Create the core lookup tables: years, regions, categories."""
    cur.execute("DROP TABLE IF EXISTS years;")
    cur.execute("DROP TABLE IF EXISTS regions;")
    cur.execute("DROP TABLE IF EXISTS categories;")
    cur.execute("DROP TABLE IF EXISTS reserves;")

    cur.execute(
        """
        CREATE TABLE years (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE regions (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reserves (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            region_id    INTEGER NOT NULL,
            amount       REAL    NOT NULL,   -- stored in mmboe
            source_note  TEXT,
            FOREIGN KEY(year_id)     REFERENCES years(id),
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(region_id)   REFERENCES regions(id)
        );
        """
    )


def _insert_dim_rows(cur: sqlite3.Cursor):
    years = [2012, 2013, 2014, 2015]
    regions = ["u.s.", "canada", "total"]
    categories = [
        ("extensions_and_discoveries", "Additions from new wells, etc."),
        ("proved_undeveloped_reserves", "PUD reserves at year end"),
        ("revisions_due_to_price", "Price-related revisions"),
        ("revisions_other", "Non-price related revisions"),
        ("sale_of_reserves", "Divestitures"),
        ("conversion_to_proved_developed", "PUD converted to PD"),
    ]

    cur.executemany("INSERT INTO years(year) VALUES (?);", [(y,) for y in years])
    cur.executemany("INSERT INTO regions(name) VALUES (?);", [(r,) for r in regions])
    cur.executemany("INSERT INTO categories(name, description) VALUES (?,?);", categories)


def _id_lookup(cur: sqlite3.Cursor, table: str, key: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE name = ?" if table != "years" else "SELECT id FROM years WHERE year = ?", (key,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"{key} not found in {table} table")
    return row[0]


def _insert_reserve_rows(cur: sqlite3.Cursor):
    """Populate the reserves fact table with both relevant and distracting rows."""

    # Helper lambdas for id caching
    cat_id = lambda name: _id_lookup(cur, "categories", name)
    reg_id = lambda name: _id_lookup(cur, "regions", name)
    yr_id  = lambda year: _id_lookup(cur, "years", year)

    rows: List[Tuple[int, int, int, float, str]] = []

    # Key numbers needed for the answer ------------------------------------------------
    rows.extend([
        # Extensions & discoveries 2014 – total 161 mmboe
        (yr_id(2014), cat_id("extensions_and_discoveries"), reg_id("total"), 161.0, "SEC filing page 42"),
        # PUD reserves 2013 – total 701 mmboe
        (yr_id(2013), cat_id("proved_undeveloped_reserves"), reg_id("total"), 701.0, "SEC filing page 41"),
        # PUD reserves 2014 – total 689 mmboe
        (yr_id(2014), cat_id("proved_undeveloped_reserves"), reg_id("total"), 689.0, "SEC filing page 41"),
    ])

    # Additional region-specific values (optional but realistic) -----------------------
    realistic_numbers = {
        # (year, category, region) : value
        (2014, "extensions_and_discoveries", "u.s."): 153,
        (2014, "extensions_and_discoveries", "canada"): 8,
        (2013, "proved_undeveloped_reserves", "u.s."): 258,
        (2013, "proved_undeveloped_reserves", "canada"): 443,
        (2014, "proved_undeveloped_reserves", "u.s."): 305,
        (2014, "proved_undeveloped_reserves", "canada"): 384,
    }
    for (y, c, r), val in realistic_numbers.items():
        rows.append((yr_id(y), cat_id(c), reg_id(r), val, "SEC supplemental table"))

    # Distracting / irrelevant rows for noise ------------------------------------------
    random.seed(42)
    for year in (2012, 2013, 2014, 2015):
        for cat in ("sale_of_reserves", "revisions_due_to_price", "revisions_other", "conversion_to_proved_developed"):
            for region in ("u.s.", "canada", "total"):
                amount = round(random.uniform(-100, 200), 1)
                rows.append((yr_id(year), cat_id(cat), reg_id(region), amount, "synthetic noise"))

    # Bulk insert
    cur.executemany(
        "INSERT INTO reserves(year_id, category_id, region_id, amount, source_note) VALUES (?,?,?,?,?);",
        rows,
    )


def create_augmented_database(db_path: str):
    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_base_tables(cur)
    _insert_dim_rows(cur)
    _insert_reserve_rows(cur)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# Entry-point
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator for Devon Energy PUD reserves question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
