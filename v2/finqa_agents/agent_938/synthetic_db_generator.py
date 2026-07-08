import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (basic version).
This script creates a minimal sqlite database that contains the information
needed to answer the question:
  "Considering the years 2017 and 2018, what was the increase observed in the
   net capitalized costs?"

Schema (basic version)
----------------------
1. cost_categories
   - id            INTEGER PRIMARY KEY
   - category_name TEXT UNIQUE NOT NULL

2. capitalized_costs
   - year          INTEGER NOT NULL
   - category_id   INTEGER NOT NULL  -- FK to cost_categories.id
   - amount        INTEGER NOT NULL  -- store numbers as integer USD dollars
   - UNIQUE(year, category_id)

Only the rows that are strictly necessary to compute the requested percentage
increase are inserted (plus a couple of additional, non-needed rows for
realism).
"""

NET_CAP_COSTS_DATA = {
    2017: 23364494,  # USD dollars (no commas, no $ sign)
    2018: 25655931,
}

# Optional extra categories to mimic the real disclosure – *not* required for
# the answer but good for realism.
EXTRA_CATEGORY_ROWS = [
    ("proved properties", {2017: 48845672, 2018: 53624809}),
    ("unproved properties", {2017: 3710069, 2018: 3705207}),
]


def initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cost_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capitalized_costs (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            UNIQUE(year, category_id),
            FOREIGN KEY (category_id) REFERENCES cost_categories(id)
        );
        """
    )
    conn.commit()


def insert_category(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO cost_categories (category_name) VALUES (?)", (name,)
    )
    conn.commit()
    cur.execute("SELECT id FROM cost_categories WHERE category_name = ?", (name,))
    (cat_id,) = cur.fetchone()
    return cat_id


def populate_core_data(conn: sqlite3.Connection):
    # Insert the primary category needed for the answer
    net_cap_cat_id = insert_category(conn, "net capitalized costs")
    cur = conn.cursor()
    for yr, amt in NET_CAP_COSTS_DATA.items():
        cur.execute(
            "INSERT OR IGNORE INTO capitalized_costs (year, category_id, amount) VALUES (?,?,?)",
            (yr, net_cap_cat_id, amt),
        )

    # Insert a couple of extra, irrelevant categories for realism
    for cat_name, year_amount_map in EXTRA_CATEGORY_ROWS:
        cat_id = insert_category(conn, cat_name)
        for yr, amt in year_amount_map.items():
            cur.execute(
                "INSERT OR IGNORE INTO capitalized_costs (year, category_id, amount) VALUES (?,?,?)",
                (yr, cat_id, amt),
            )

    conn.commit()


def main(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        initialise_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()
    main(args.output)
