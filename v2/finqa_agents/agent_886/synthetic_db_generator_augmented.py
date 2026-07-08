import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
Synthetic Database Generator – Augmented Version
================================================
This script creates a *richer* SQLite database that still contains the
information required to answer the question:

    "What was the average capital expenditures, in millions, for 2016 and 2015?"

Compared with the initial version, the CAPEX figures are now **hidden** inside a
multi-table, multi-category *quarterly* data model.  To obtain the annual CAPEX
number one has to:

1. Map the textual category "CAPEX" to its internal *category_id* (table
   `categories`).
2. Retrieve **four** quarterly records for the chosen year from
   `quarterly_expenses`.
3. Sum the four quarters to obtain the annual figure.

Extra years and plenty of non-CAPEX categories/records are inserted to create
noise and increase the solution path length.
"""

###############################################################################
# Helper functions
###############################################################################

def _rm_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)

def _connect(db_path: str) -> sqlite3.Connection:
    return sqlite3.connect(db_path)

###############################################################################
# Schema creation
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE quarterly_expenses (
            year            INTEGER NOT NULL,
            quarter         INTEGER CHECK(quarter BETWEEN 1 AND 4),
            category_id     INTEGER NOT NULL,
            amount_million  INTEGER NOT NULL,
            PRIMARY KEY (year, quarter, category_id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )
    conn.commit()

###############################################################################
# Data seeding helpers
###############################################################################

def _insert_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert a fixed set of expense categories and return name→id mapping."""
    categories = [
        "CAPEX",
        "OPEX",
        "R&D",
        "SG&A",
    ]
    cur = conn.cursor()
    for idx, name in enumerate(categories, start=1):
        cur.execute("INSERT INTO categories (id, name) VALUES (?, ?);", (idx, name))
    conn.commit()
    return {name: idx for idx, name in enumerate(categories, start=1)}


def _seed_quarterly_expenses(conn: sqlite3.Connection, cat_id_map: Dict[str, int]):
    """Populate quarterly_expenses with a mix of CAPEX and non-CAPEX data."""

    # Helper to create four roughly even quarters that sum to the desired total
    def split_into_quarters(total: int) -> List[int]:
        base = total // 4
        remainder = total % 4
        # Spread the remainder over the first few quarters for determinism
        return [base + (1 if i < remainder else 0) for i in range(4)]

    # Annual CAPEX we *care* about (must match scenario numbers)
    annual_capex: Dict[int, int] = {
        2015: 90,
        2016: 64,
        2017: 81,
    }

    # Add a couple more distracting years
    annual_capex[2014] = 72
    annual_capex[2018] = 95

    cur = conn.cursor()

    # Insert CAPEX rows year by year
    for year, total in annual_capex.items():
        q_values = split_into_quarters(total)
        for q, val in enumerate(q_values, start=1):
            cur.execute(
                """
                INSERT INTO quarterly_expenses (year, quarter, category_id, amount_million)
                VALUES (?, ?, ?, ?);
                """,
                (year, q, cat_id_map["CAPEX"], val),
            )

    # Insert **noise**: many other categories with arbitrary numbers
    import random

    random.seed(42)  # deterministic noise
    noise_years = range(2014, 2019)
    other_cats = [c for c in cat_id_map if c != "CAPEX"]
    for year in noise_years:
        for quarter in range(1, 5):
            for cat_name in other_cats:
                cur.execute(
                    "INSERT INTO quarterly_expenses (year, quarter, category_id, amount_million) VALUES (?,?,?,?);",
                    (
                        year,
                        quarter,
                        cat_id_map[cat_name],
                        random.randint(10, 150),  # arbitrary noise amount
                    ),
                )
    conn.commit()

###############################################################################
# Main entry point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Synthetic Finance DB Generator – Augmented Version"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to output SQLite DB file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    _rm_if_exists(args.output)
    conn = _connect(args.output)
    try:
        create_schema(conn)
        cat_map = _insert_categories(conn)
        _seed_quarterly_expenses(conn, cat_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
