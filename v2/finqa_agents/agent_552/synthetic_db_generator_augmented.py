import sqlite3
import argparse
import os
from typing import Optional, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a richer SQLite database that contains *much* more structure than what
is strictly required to answer the question.  The goal is to introduce extra
joins, a hierarchy of loan categories, multiple fiscal years, multiple
institutions and nested sub-categories so that an agent has to reason through
several hops (category → parent → aggregation) in order to reconstruct the
figure for

    "loans backed by commercial real estate"  (Goldman Sachs, FY-2016)

and then compare that with the total loans receivable gross for the same
institution and year.

Schema
======
1. institutions         (id, name)
2. fiscal_years         (id, year)
3. loan_categories      (id, name, parent_id NULLABLE)
   – allows a tree / DAG of categories (e.g. Commercial RE is child of
     "Loans backed by real estate", which is child of "Total loans receivable
     gross").  Leaf categories hold the actual booked numbers; internal nodes
     can be derived via SUM or explicitly stored (we explicitly store the
     aggregated *Total loans receivable gross* so that agents might attempt to
     double-count if not careful.)
4. loan_amounts         (id, institution_id, category_id, year_id, amount_mn)

Extra (distractor) data
=======================
• Another institution ("Dummy Bank Corp.") for 2016/2015, with different
  numbers.
• For Goldman Sachs 2016 we additionally split the Commercial Real-Estate
  bucket into two geographic sub-buckets – US and International – whose sum is
  the true reported 4,761.  The parent row holds 4,761 as well so that agents
  have the choice of summing the children or reading the stored parent value.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_db_removed(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)


def _execute_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    cur.executemany(sql, rows)


def build_augmented_database(db_path: str):
    _ensure_db_removed(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE institutions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE loan_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            parent_id   INTEGER REFERENCES loan_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE loan_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            institution_id  INTEGER NOT NULL REFERENCES institutions(id),
            category_id     INTEGER NOT NULL REFERENCES loan_categories(id),
            year_id         INTEGER NOT NULL REFERENCES fiscal_years(id),
            amount_mn       REAL    NOT NULL                     -- stored in $ millions
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    institutions = [
        ("The Goldman Sachs Group, Inc.",),
        ("Dummy Bank Corp.",),
    ]
    _execute_many(cur, "INSERT INTO institutions(name) VALUES (?);", institutions)

    years = [(2016,), (2015,)]
    _execute_many(cur, "INSERT INTO fiscal_years(year) VALUES (?);", years)

    # Helper to fetch IDs quickly ------------------------------------------------
    def get_id(table: str, key_col: str, value) -> int:
        cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?", (value,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"{value} not found in {table}")
        return row[0]

    gs_id = get_id("institutions", "name", "The Goldman Sachs Group, Inc.")
    dummy_id = get_id("institutions", "name", "Dummy Bank Corp.")

    fy16 = get_id("fiscal_years", "year", 2016)
    fy15 = get_id("fiscal_years", "year", 2015)

    # ------------------------------------------------------------------
    # Build category hierarchy  (parents before children to satisfy FK)
    # ------------------------------------------------------------------
    categories = [
        ("total loans receivable gross", None),
        ("corporate loans", "total loans receivable gross"),
        ("loans to private wealth management clients", "total loans receivable gross"),
        ("loans backed by real estate", "total loans receivable gross"),
        ("loans backed by commercial real estate", "loans backed by real estate"),
        ("commercial real estate – US", "loans backed by commercial real estate"),
        ("commercial real estate – international", "loans backed by commercial real estate"),
        ("loans backed by residential real estate", "loans backed by real estate"),
        ("other loans", "total loans receivable gross"),
    ]

    # Insert categories and keep mapping
    name_to_id = {}
    for cat_name, parent_name in categories:
        parent_id = name_to_id.get(parent_name)
        cur.execute(
            "INSERT INTO loan_categories(name, parent_id) VALUES (?, ?);",
            (cat_name, parent_id),
        )
        name_to_id[cat_name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Insert fact data (loan_amounts)
    # ------------------------------------------------------------------
    # Goldman Sachs – 2016 (split Commercial RE into 2 sub buckets)
    gs_2016_amounts = [
        (name_to_id["corporate loans"], 24837),
        (name_to_id["loans to private wealth management clients"], 13828),
        (name_to_id["commercial real estate – US"], 3000),
        (name_to_id["commercial real estate – international"], 1761),  # 3000 + 1761 = 4761
        (name_to_id["loans backed by residential real estate"], 3865),
        (name_to_id["other loans"], 2890),
        # store the reported total as its own row even though it can be derived
        (name_to_id["total loans receivable gross"], 50181),
    ]

    gs_2015_amounts = [
        (name_to_id["corporate loans"], 20740),
        (name_to_id["loans to private wealth management clients"], 13961),
        (name_to_id["commercial real estate – US"], 3200),
        (name_to_id["commercial real estate – international"], 2071),  # 5271 total
        (name_to_id["loans backed by residential real estate"], 2316),
        (name_to_id["other loans"], 3533),
        (name_to_id["total loans receivable gross"], 45821),
    ]

    # Dummy Bank – 2016/2015 (irrelevant but adds noise)
    dummy_2016_amounts = [
        (name_to_id["corporate loans"], 18000),
        (name_to_id["loans to private wealth management clients"], 5000),
        (name_to_id["commercial real estate – US"], 4200),
        (name_to_id["commercial real estate – international"], 1500),
        (name_to_id["loans backed by residential real estate"], 6100),
        (name_to_id["other loans"], 2100),
        (name_to_id["total loans receivable gross"], 36900),
    ]

    dummy_2015_amounts = [
        (name_to_id["corporate loans"], 16000),
        (name_to_id["loans to private wealth management clients"], 4800),
        (name_to_id["commercial real estate – US"], 3800),
        (name_to_id["commercial real estate – international"], 1300),
        (name_to_id["loans backed by residential real estate"], 5500),
        (name_to_id["other loans"], 1950),
        (name_to_id["total loans receivable gross"], 33350),
    ]

    def _rows(institution_id: int, year_id: int, data: List[Tuple[int, float]]):
        for cat_id, amount in data:
            yield (institution_id, cat_id, year_id, amount)

    all_rows = list(_rows(gs_id, fy16, gs_2016_amounts)) + \
               list(_rows(gs_id, fy15, gs_2015_amounts)) + \
               list(_rows(dummy_id, fy16, dummy_2016_amounts)) + \
               list(_rows(dummy_id, fy15, dummy_2015_amounts))

    _execute_many(
        cur,
        "INSERT INTO loan_amounts(institution_id, category_id, year_id, amount_mn) VALUES (?,?,?,?);",
        all_rows,
    )

    # Optional: simple indices to speed up queries
    cur.execute("CREATE INDEX idx_amount_lookup ON loan_amounts(institution_id, category_id, year_id);")

    conn.commit()
    conn.close()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
