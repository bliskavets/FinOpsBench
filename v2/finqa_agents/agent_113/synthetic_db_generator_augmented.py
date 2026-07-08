import argparse
import sqlite3
from typing import List, Tuple, Dict

"""
Augmented synthetic-database generator
--------------------------------------
Builds a richer schema than the minimal version used earlier.  The goal is to
force a multi-hop retrieval path for the key figure (Research & Development
expense in 2019 / 2018) by storing that number only in *sub-categories* rather
than as one ready-made aggregate row.

Schema
======
expense_categories
    id          INTEGER  primary-key
    name        TEXT     unique – snake_case naming convention
    parent_id   INTEGER  nullable FK → expense_categories.id (hierarchical)

financial_records
    id          INTEGER  primary-key
    category_id INTEGER  FK → expense_categories.id
    fiscal_year INTEGER  e.g. 2019
    amount      REAL

Data
====
Top-level categories that appear in the scenario description are inserted, but
for "research_and_development" *no* direct financial_records rows are stored.
Instead three child categories hold its totals:
    rnd_personnel, rnd_lab_supplies, rnd_outsourcing.
This forces an agent to (1) enumerate sub-categories, (2) pull each amount,
(3) sum them, and only then compute the YoY growth rate.

Extra noise rows for 2020 + unrelated sub-categories are added to complicate
the search space.
"""

# -----------------------------------------------------------------------------
# Utility helpers for data definition
# -----------------------------------------------------------------------------

def to_rows(mapping: Dict[str, Dict[int, float]]) -> List[Tuple[str, int, float]]:
    """Flatten {category: {year: amount}} into list of tuples."""
    rows: List[Tuple[str, int, float]] = []
    for cat, year_dict in mapping.items():
        for yr, amt in year_dict.items():
            rows.append((cat, yr, amt))
    return rows


# ----------------------
# Raw numeric definitions
# ----------------------

# Sub-categories for R&D (the *only* place where these numbers live)
rnd_breakdown = {
    "rnd_personnel": {2019: 50000, 2018: 54000, 2017: 34000},
    "rnd_lab_supplies": {2019: 15000, 2018: 17000, 2017: 11258},
    "rnd_outsourcing": {2019: 10305, 2018: 10444, 2017: 6000},
}

# Direct records for other high-level categories
other_categories = {
    "cost_of_sales": {2019: 20628, 2018: 18733, 2017: 12569},
    "selling_marketing_general_and_administrative": {
        2019: 51829,
        2018: 50988,
        2017: 40361,
    },
    "special_charges": {2019: 2538, 2018: 2014, 2017: 2014},
    "total_stock_based_compensation_expense": {
        2019: 150300,
        2018: 151165,
        2017: 104188,
    },
}

# Irrelevant noise rows to distract an agent
noise = {
    "rnd_misc_trial": {2020: 999},  # unrelated future year
    "marketing_event_expense": {2019: 1234},
}

ALL_NUMERIC_ROWS = {}
ALL_NUMERIC_ROWS.update(rnd_breakdown)
ALL_NUMERIC_ROWS.update(other_categories)
ALL_NUMERIC_ROWS.update(noise)

# -----------------
# Schema operations
# -----------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    UNIQUE NOT NULL,
            parent_id  INTEGER,
            FOREIGN KEY(parent_id) REFERENCES expense_categories(id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_records (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            FOREIGN KEY(category_id) REFERENCES expense_categories(id),
            UNIQUE(category_id, fiscal_year)
        );
        """
    )
    conn.commit()


def insert_categories(conn: sqlite3.Connection):
    """Insert top-level + child categories and keep a mapping {name → id}."""
    cur = conn.cursor()

    # First, the obvious parents
    parents = [
        "cost_of_sales",
        "research_and_development",
        "selling_marketing_general_and_administrative",
        "special_charges",
        "total_stock_based_compensation_expense",
    ]
    for p in parents:
        cur.execute(
            "INSERT OR IGNORE INTO expense_categories (name, parent_id) VALUES (?, NULL);",
            (p,),
        )

    # Children for R&D
    rd_children = [
        "rnd_personnel",
        "rnd_lab_supplies",
        "rnd_outsourcing",
    ]
    # Noise child category unrelated to total R&D
    rd_noise_child = ["rnd_misc_trial"]

    # Fetch parent id for R&D
    cur.execute("SELECT id FROM expense_categories WHERE name = 'research_and_development';")
    rd_parent_id = cur.fetchone()[0]

    for child in rd_children + rd_noise_child:
        cur.execute(
            "INSERT OR IGNORE INTO expense_categories (name, parent_id) VALUES (?, ?);",
            (child, rd_parent_id),
        )

    # Additional single-layer categories (noise)
    cur.execute(
        "INSERT OR IGNORE INTO expense_categories (name, parent_id) VALUES ('marketing_event_expense', NULL);"
    )

    conn.commit()

    # Build mapping dict
    cur.execute("SELECT id, name FROM expense_categories;")
    mapping = {name: cid for cid, name in cur.fetchall()}
    return mapping


def insert_financial_records(conn: sqlite3.Connection, cat_id_map: Dict[str, int]):
    cur = conn.cursor()

    rows = [(cat_id_map[name], year, amt) for name, year, amt in to_rows(ALL_NUMERIC_ROWS)]
    cur.executemany(
        "INSERT OR REPLACE INTO financial_records (category_id, fiscal_year, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# --------------
# Main generator
# --------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to create augmented SQLite database",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_schema(conn)
    cat_id_map = insert_categories(conn)
    insert_financial_records(conn, cat_id_map)
    conn.close()


if __name__ == "__main__":
    main()