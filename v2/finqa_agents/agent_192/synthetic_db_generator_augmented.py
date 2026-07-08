import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# ------------------------------ Helper functions ------------------------------

def _exec_many(cursor: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Convenience wrapper around executemany with commit handled upstream."""
    cursor.executemany(sql, rows)


# --------------------------- Main generator logic -----------------------------

def generate_augmented_db(db_path: str):
    """Create a richer SQLite database that still contains the information
    necessary to compute the mathematical range for the *foreign currency
    translation adjustment* item for 2013 and 2014, but with many additional
    tables, rows and attributes to increase reasoning complexity.
    """

    # Ensure the directory exists so SQLite can place the file
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # If a previous version exists, remove it – fresh start each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Categorical tables (normalisation layer)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE item_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES item_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            unit TEXT NOT NULL DEFAULT 'USD',
            source_note TEXT,
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate item categories
    # ------------------------------------------------------------------
    categories = [
        ("Intangible Assets",),
        ("Liabilities",),
        ("Revenues",),
        ("Expenses",),
        ("Equity",),
    ]
    _exec_many(cur, "INSERT INTO item_categories (category_name) VALUES (?);", categories)

    # Retrieve category IDs for convenience
    cur.execute("SELECT id, category_name FROM item_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. Populate items (many irrelevant ones for decoy purposes)
    # ------------------------------------------------------------------
    items_to_add = [
        ("foreign currency translation adjustment", cat_map["Intangible Assets"]),
        ("goodwill", cat_map["Intangible Assets"]),
        ("brand trademarks", cat_map["Intangible Assets"]),
        ("fuel cost hedge adjustment", cat_map["Expenses"]),
        ("catering revenue", cat_map["Revenues"]),
        ("long-term debt", cat_map["Liabilities"]),
        ("paid-in capital", cat_map["Equity"]),
    ]
    _exec_many(cur, "INSERT INTO items (name, category_id) VALUES (?, ?);", items_to_add)

    # Fetch item IDs
    cur.execute("SELECT id, name FROM items;")
    item_map = {name: iid for iid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 4. Insert financial_amounts – include many extra rows spanning 2011-2016
    # ------------------------------------------------------------------
    random.seed(42)  # deterministic noise

    rows: List[Tuple] = []

    # Helper to fabricate random numbers (noise not used in the task)
    def rand_amount():
        return random.randint(-50000, 50000)

    fiscal_years = range(2011, 2017)  # 2011-2016 inclusive

    # Insert decoy data for every other item first
    for item_name in items_to_add:
        name = item_name[0]
        if name == "foreign currency translation adjustment":
            continue  # we will handle the target item separately below
        for yr in fiscal_years:
            rows.append((item_map[name], yr, rand_amount(), "USD", "synthetic generated"))

    # Now insert TRUE data for the target item, plus additional noise years
    target_values = {
        2012: rand_amount(),  # noise year before 2013
        2013: 9246,           # true as per disclosure (in thousands)
        2014: -26074,         # true as per disclosure (in thousands)
        2015: rand_amount(),  # noise year after 2014
    }

    for yr, amount in target_values.items():
        rows.append((item_map["foreign currency translation adjustment"], yr, amount, "USD", "disclosure or synthetic"))

    _exec_many(
        cur,
        """
        INSERT INTO financial_amounts (item_id, fiscal_year, amount_thousands, unit, source_note)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


# ------------------------------ Script CLI ------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB containing multiple tables and decoy data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
