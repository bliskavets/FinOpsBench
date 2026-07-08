import argparse
import sqlite3
import os
import random
from datetime import datetime

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
Adds extra complexity beyond the minimal DB by
1. Introducing a category dimension (so Rent Expense is split into two sub-categories).
2. Storing every SG&A category for multiple fiscal years (noise data).
3. Creating a small category hierarchy table that is NOT strictly needed for
   solving the task, but makes the schema look more realistic.

Schema
------
expense_categories(
    id                  INTEGER PRIMARY KEY,
    category_name       TEXT UNIQUE,
    parent_category_id  INTEGER NULL,
    FOREIGN KEY(parent_category_id) REFERENCES expense_categories(id)
)

sga_expense(
    year                INTEGER,          -- fiscal year (e.g., 2014)
    category_id         INTEGER,          -- FK → expense_categories.id
    amount_million      REAL,             -- stored in millions of USD
    PRIMARY KEY(year, category_id),
    FOREIGN KEY(category_id) REFERENCES expense_categories(id)
)
"""

###########################################################################
# Helper functions                                                        #
###########################################################################

CATEGORIES = [
    ("Rent Expense – Base",        None),   # parent None indicates top-level
    ("Rent Expense – Contingent",   None),
    # Noise SG&A categories (not needed to answer the question)
    ("Utilities",                   None),
    ("Insurance",                   None),
    ("Office Supplies",             None),
    ("Travel",                      None),
]

# Target years for which we hold data.
YEARS = [2013, 2014, 2015, 2016]  # 2016 is pure noise here.

# Ground-truth amounts for the two rent sub-categories.
RENT_DATA = {
    2013: {"base": 34.0, "cont": 7.8},
    2014: {"base": 48.0, "cont": 11.0},
    2015: {"base": 72.0, "cont": 11.0},
}

# Noise generator for other SG&A categories (keeps the agent busy).
random.seed(42)

def random_amount():
    """Return a pseudo-random SG&A amount in millions."""
    return round(random.uniform(10.0, 120.0), 1)

###########################################################################
# Core DB Generation Logic                                                #
###########################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id                  INTEGER PRIMARY KEY,
            category_name       TEXT UNIQUE NOT NULL,
            parent_category_id  INTEGER NULL,
            FOREIGN KEY(parent_category_id) REFERENCES expense_categories(id)
        );

        CREATE TABLE IF NOT EXISTS sga_expense (
            year            INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount_million  REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY(category_id) REFERENCES expense_categories(id)
        );
        """
    )
    conn.commit()


def populate_categories(conn: sqlite3.Connection):
    cur = conn.cursor()
    for name, parent_id in CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO expense_categories(category_name, parent_category_id) VALUES (?, ?);",
            (name, parent_id),
        )
    conn.commit()


def populate_expense_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Fetch category IDs once.
    cat_rows = cur.execute("SELECT id, category_name FROM expense_categories;").fetchall()
    id_by_name = {name: cid for cid, name in cat_rows}

    for yr in YEARS:
        for cat_name in id_by_name.keys():
            cid = id_by_name[cat_name]
            if cat_name.startswith("Rent Expense"):
                # Inject ground-truth rent numbers where we have them; otherwise noise.
                if yr in RENT_DATA:
                    key = "base" if "Base" in cat_name else "cont"
                    if key in RENT_DATA[yr]:
                        amt = RENT_DATA[yr][key]
                    else:
                        amt = random_amount()
                else:
                    amt = random_amount()
            else:
                amt = random_amount()
            cur.execute(
                "INSERT OR REPLACE INTO sga_expense(year, category_id, amount_million) VALUES (?, ?, ?);",
                (yr, cid, amt),
            )
    conn.commit()

###########################################################################
# Entrypoint                                                              #
###########################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored",
    )
    args = parser.parse_args()

    # Recreate from scratch for idempotency.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_categories(conn)
        populate_expense_data(conn)
    finally:
        conn.close()

    print(f"[INFO] Synthetic augmented DB generated at {args.output} – {datetime.now().isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()