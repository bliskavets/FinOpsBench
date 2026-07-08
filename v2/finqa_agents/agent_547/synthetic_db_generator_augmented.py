import argparse
import sqlite3
import os

"""
Augmented Synthetic Database Generator for the PPG credit-related scenario.

This version purposefully makes the retrieval path longer by splitting the
figures that are needed for the final answer (letters of credit, surety bonds
and guarantees) into finer-grained categories that have to be recombined later.

Schema overview
===============
1. fiscal_year
   -------------
   id   INTEGER  PRIMARY KEY AUTOINCREMENT
   year INTEGER  UNIQUE NOT NULL

2. commitment_category
   -------------------
   id   INTEGER  PRIMARY KEY AUTOINCREMENT
   name TEXT     UNIQUE NOT NULL            -- e.g. "letters_of_credit"

3. yearly_commitment_amount
   ----------------------------------------------
   year_id      INTEGER  REFERENCES fiscal_year(id)
   category_id  INTEGER  REFERENCES commitment_category(id)
   amount_mn    REAL     NOT NULL             -- value in millions of USD
   PRIMARY KEY (year_id, category_id)

The numbers that are *actually* required to answer the question are stored as
follows for fiscal-year 2011:
   • letters_of_credit …… 70.0
   • surety_bonds ……… 52.0
   • guarantees_domestic …… 45.0
   • guarantees_international 45.0
Sum = 212.0  ⇒  212 000 000 dollars (correct answer)

To increase difficulty, we also insert:
   • several decoy categories ("unused_lines", "lease_commitments", …)
   • the same core categories for other years (2010, 2012, 2013) with different
     amounts, so the agent must pick the right year.

We *also* keep the two original tables (credit_commitments, guarantees)
created in the non-augmented environment so that naïve agents may mistakenly
use them; however, only the fine-grained tables contain the information needed
by the reference solution for the augmented set of tools.
"""

def create_core_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_category (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_commitment_amount (
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_mn REAL NOT NULL,
            PRIMARY KEY (year_id, category_id),
            FOREIGN KEY (year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY (category_id) REFERENCES commitment_category(id)
        );
        """
    )

    conn.commit()


def create_legacy_tables(conn: sqlite3.Connection):
    """Re-create the legacy tables from the simple environment as decoys."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_commitments (
            year INTEGER PRIMARY KEY,
            letters_surety_million REAL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS guarantees (
            year INTEGER PRIMARY KEY,
            guarantees_million REAL
        );
        """
    )
    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, key_field: str, value):
    """Insert the value into `table` if it does not exist and return its id."""
    cur.execute(f"SELECT id FROM {table} WHERE {key_field} = ?;", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    # Insert and fetch the new id
    cur.execute(f"INSERT INTO {table} ({key_field}) VALUES (?);", (value,))
    return cur.lastrowid


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Years we populate
    years_data = [2010, 2011, 2012, 2013]

    # Categories (fine-grained)
    category_names = [
        "letters_of_credit",
        "surety_bonds",
        "guarantees_domestic",
        "guarantees_international",
        # decoys
        "unused_lines",
        "lease_commitments",
        "other_credit",
    ]

    # Register all years and categories – get their IDs
    year_ids = {y: _get_id(cur, "fiscal_year", "year", y) for y in years_data}
    cat_ids = {name: _get_id(cur, "commitment_category", "name", name) for name in category_names}

    # Helper to insert amount
    def add(year: int, cat_name: str, amount_mn: float):
        cur.execute(
            """
            INSERT OR REPLACE INTO yearly_commitment_amount (year_id, category_id, amount_mn)
            VALUES (?, ?, ?);
            """,
            (year_ids[year], cat_ids[cat_name], amount_mn),
        )

    # --- Populate figures (amounts in millions) ---
    # 2010
    add(2010, "letters_of_credit", 65.0)
    add(2010, "surety_bonds", 52.0)
    add(2010, "guarantees_domestic", 50.0)
    add(2010, "guarantees_international", 42.0)

    # 2011  –  the *correct* year
    add(2011, "letters_of_credit", 70.0)
    add(2011, "surety_bonds", 52.0)
    add(2011, "guarantees_domestic", 45.0)
    add(2011, "guarantees_international", 45.0)

    # 2012  –  distractor amounts
    add(2012, "letters_of_credit", 67.0)
    add(2012, "surety_bonds", 52.0)
    add(2012, "guarantees_domestic", 48.0)
    add(2012, "guarantees_international", 48.0)

    # 2013  –  another distractor
    add(2013, "letters_of_credit", 68.0)
    add(2013, "surety_bonds", 55.0)
    add(2013, "guarantees_domestic", 46.0)
    add(2013, "guarantees_international", 46.0)

    # Decoy categories (random plausible amounts)
    import random
    for y in years_data:
        for decoy in ["unused_lines", "lease_commitments", "other_credit"]:
            add(y, decoy, random.uniform(80.0, 200.0))

    conn.commit()


def populate_legacy_data(conn: sqlite3.Connection):
    """Populate the simple tables with the *same* numbers used previously."""
    cur = conn.cursor()

    credit_data = [
        (2010, 117.0),
        (2011, 122.0),
        (2012, 119.0),
    ]
    guarantee_data = [
        (2010, 92.0),
        (2011, 90.0),
        (2012, 96.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO credit_commitments (year, letters_surety_million) VALUES (?, ?);",
        credit_data,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO guarantees (year, guarantees_million) VALUES (?, ?);",
        guarantee_data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for PPG scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (will be overwritten if it exists)",
    )
    args = parser.parse_args()

    db_path = args.output
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    # Re-create the database from scratch
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_core_tables(conn)
        create_legacy_tables(conn)
        populate_core_data(conn)
        populate_legacy_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
