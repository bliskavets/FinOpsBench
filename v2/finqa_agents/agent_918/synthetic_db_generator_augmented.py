import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer / more decoupled sqlite schema than the basic one.  The goal is to
force an agent to join multiple tables (years, partners, categories) to recover the
numbers that are directly available in the simple database.

Schema overview
===============
1. partners
   id INTEGER  PK
   name TEXT   UNIQUE  -- e.g. "bayer healthcare", "sanofi-aventis" ...

2. revenue_categories
   id INTEGER PK
   name TEXT  UNIQUE  -- e.g. "collaboration", "technology licensing"

3. revenue_facts
   id INTEGER PK
   fiscal_year INTEGER NOT NULL               -- e.g. 2009
   partner_id  INTEGER REFERENCES partners(id)  -- NULL allowed for non-partner lines
   category_id INTEGER REFERENCES revenue_categories(id)
   amount_millions REAL NOT NULL

   (partner_id, category_id, fiscal_year) is *not* declared UNIQUE because there
   can be multiple rows per combo (e.g. different quarters).  Aggregation will be
   required.

4. total_revenue_by_year
   fiscal_year INTEGER PRIMARY KEY
   amount_millions REAL NOT NULL

5. quarterly_revenue   -- distraction table; not required for the answer
   id INTEGER PK
   fiscal_year INTEGER
   fiscal_quarter INTEGER  -- 1-4
   category_id INTEGER
   amount_millions REAL

Only the first four tables are really needed; the fifth is to add noise.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Lightweight wrapper around executemany with commit."""
    cur.executemany(sql, rows)

###############################################################################
# Build DB                                                                    #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS partners (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_facts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL,
            partner_id   INTEGER,
            category_id  INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(partner_id)  REFERENCES partners(id),
            FOREIGN KEY(category_id) REFERENCES revenue_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_revenue_by_year (
            fiscal_year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES revenue_categories(id)
        );
        """
    )

    conn.commit()


def populate_static_tables(conn: sqlite3.Connection):
    """Insert partners and categories."""
    cur = conn.cursor()

    partners = [
        ("bayer healthcare",),
        ("sanofi-aventis",),
        ("johnson & johnson",),  # noise partner
    ]

    _exec_many(cur, "INSERT OR IGNORE INTO partners (name) VALUES (?);", partners)

    categories = [
        ("collaboration",),
        ("technology licensing",),
        ("product sales",),
        ("contract research",),
    ]
    _exec_many(cur, "INSERT OR IGNORE INTO revenue_categories (name) VALUES (?);", categories)

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, name: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{name} not found in {table}")
    return row[0]


def populate_revenue_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper mapping
    get_cat = lambda cat: _get_id(cur, "revenue_categories", cat)
    get_partner = lambda name: _get_id(cur, "partners", name)

    collab_cat = get_cat("collaboration")
    tech_cat   = get_cat("technology licensing")
    sales_cat  = get_cat("product sales")
    contract_cat = get_cat("contract research")

    # Core data from the original table (amounts already in millions).
    rows_revenue_facts = [
        # 2009 collaboration
        (2009, get_partner("sanofi-aventis"), collab_cat, 247.2),
        (2009, get_partner("bayer healthcare"), collab_cat, 67.3),
        # 2008 collaboration
        (2008, get_partner("sanofi-aventis"), collab_cat, 154.0),
        (2008, get_partner("bayer healthcare"), collab_cat, 31.2),
        # Add some extra partner for 2009 as noise
        (2009, get_partner("johnson & johnson"), collab_cat, 5.0),
        # Other revenue categories (partner_id NULL):
        (2009, None, tech_cat, 40.0),
        (2009, None, sales_cat, 18.4),
        (2009, None, contract_cat, 6.4),
        (2008, None, tech_cat, 40.0),
        (2008, None, sales_cat, 6.3),
        (2008, None, contract_cat, 7.0),
    ]

    _exec_many(
        cur,
        """
        INSERT INTO revenue_facts (fiscal_year, partner_id, category_id, amount_millions)
        VALUES (?,?,?,?);
        """,
        rows_revenue_facts,
    )

    # total revenue table (ground truth summary lines)
    totals = [
        (2009, 379.3),
        (2008, 238.5),
        (2010, 450.0),  # noise year
    ]
    _exec_many(
        cur,
        "INSERT INTO total_revenue_by_year (fiscal_year, amount_millions) VALUES (?,?);",
        totals,
    )

    # Insert quarterly revenue rows (all noise; not required for final answer)
    import random
    for yr in (2008, 2009, 2010):
        for q in (1, 2, 3, 4):
            for cat_id in (collab_cat, tech_cat, sales_cat, contract_cat):
                amt = round(random.uniform(5.0, 150.0), 2)
                cur.execute(
                    """
                    INSERT INTO quarterly_revenue (fiscal_year, fiscal_quarter, category_id, amount_millions)
                    VALUES (?,?,?,?);
                    """,
                    (yr, q, cat_id, amt),
                )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure clean slate so that data is deterministic

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        populate_static_tables(conn)
        populate_revenue_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
