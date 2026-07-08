import argparse
import os
import sqlite3

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the basic version.  The purpose is
not only to hold the minimal data required for the final answer but also to
introduce extra structure / noise so that an LLM agent must reason through a
more‐complex schema.

The resulting database (default name: ``synthetic_finance.db``) contains the
following tables:

1. purchase_schedule
   id     INTEGER PRIMARY KEY AUTOINCREMENT
   year   TEXT                      -- e.g. "2017", "thereafter", "total"
   amount REAL NOT NULL             -- numeric amount (millions of USD)

2. obligation_categories            -- catalogue of high-level obligation
   id     INTEGER PRIMARY KEY AUTOINCREMENT
   name   TEXT UNIQUE NOT NULL      -- e.g. "helium", "hyco", ...

3. obligation_details               -- each purchase obligation item, linked
                                      to a category
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   category_id   INTEGER  NOT NULL  -- FK → obligation_categories(id)
   description   TEXT
   amount        REAL     NOT NULL
   FOREIGN KEY(category_id) REFERENCES obligation_categories(id)

Extra rows are inserted into tables 2 & 3 that are *irrelevant* for the
question so that a naïve agent might be distracted.  Crucially, the
helium-related obligations are deliberately split into **two rows** to force
an aggregation step when computing their total.
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_fresh_db(path: str):
    """Delete *path* if it already exists so the generator is idempotent."""
    if os.path.exists(path):
        os.remove(path)


def _build_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE purchase_schedule (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   TEXT UNIQUE,
            amount REAL NOT NULL
        );
        
        CREATE TABLE obligation_categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );
        
        CREATE TABLE obligation_details (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            description   TEXT,
            amount        REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id)
        );
        """
    )


def _populate_data(cur: sqlite3.Cursor):
    # 1) purchase_schedule ---------------------------------------------------
    purchase_rows = [
        ("2017",       942.0),
        ("2018",       525.0),
        ("2019",       307.0),
        ("2020",       298.0),
        ("2021",       276.0),
        ("thereafter", 2983.0),
        ("total",      5331.0),
    ]
    cur.executemany("INSERT INTO purchase_schedule (year, amount) VALUES (?, ?);", purchase_rows)

    # 2) obligation_categories ----------------------------------------------
    categories = [
        ("helium",),   # id 1 –  the one we ultimately care about
        ("hyco",),
        ("power & natural gas",),
        ("plant & equipment",),
        ("other",),
    ]
    cur.executemany("INSERT INTO obligation_categories (name) VALUES (?);", categories)

    # Helper to resolve category name → id
    cur.execute("SELECT id, name FROM obligation_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # 3) obligation_details --------------------------------------------------
    obligation_items = [
        # --- helium obligations (split into two separate rows) --------------
        (cat_map["helium"], "Crude helium feedstock supply agreements", 2500.0),
        (cat_map["helium"], "Refined helium long-term purchase contracts", 1500.0),

        # --- other categories (decoys) -------------------------------------
        (cat_map["hyco"],   "Feedstock supply for HYCO facilities",          330.0),
        (cat_map["power & natural gas"], "Electric power & natural-gas commitments", 700.0),
        (cat_map["plant & equipment"],   "Capital expenditure commitments",   350.0),
        (cat_map["other"],  "Miscellaneous purchase commitments",            451.0),
    ]
    cur.executemany(
        """
        INSERT INTO obligation_details (category_id, description, amount)
        VALUES (?, ?, ?);
        """,
        obligation_items,
    )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    _ensure_fresh_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _build_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file should be created (will be overwritten if already exists)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
