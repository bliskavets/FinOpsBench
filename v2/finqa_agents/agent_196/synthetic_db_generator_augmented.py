import argparse
import sqlite3
import random
from datetime import datetime

"""
Augmented synthetic database generator for the benefit-payment scenario
---------------------------------------------------------------------
Compared with the initial minimal version, the database schema is now
split over multiple tables and contains extra, deliberately irrelevant
information (noise) meant to make the reasoning path for an agent more
challenging.

Schema overview
===============
1. benefit_years
      id INTEGER PRIMARY KEY AUTOINCREMENT
      label TEXT UNIQUE               e.g. "2007", "2010-2014"
2. benefit_categories
      id INTEGER PRIMARY KEY AUTOINCREMENT
      name TEXT UNIQUE               e.g. "pension", "other_postretirement"
3. benefit_payments
      year_id INTEGER                FK → benefit_years(id)
      category_id INTEGER            FK → benefit_categories(id)
      amount INTEGER                 whole USD millions
      PRIMARY KEY (year_id, category_id)

4. espp_sales  (an *irrelevant* distraction table)
      year INTEGER
      shares_sold INTEGER
      avg_discount_price REAL

Only tables 1–3 are necessary to answer the question, yet all four will
be created and populated to provide additional complexity.
"""

# ---------------------------------------------------------------------------
# CONSTANT DATA (ground-truth values required for the task) -----------------
# ---------------------------------------------------------------------------
BENEFIT_DATA_CORE = {
    "2005": {"pension": 125, "other_postretirement": 30},
    "2006": {"pension": 132, "other_postretirement": 31},
    "2007": {"pension": 143, "other_postretirement": 31},  # <-- our target year
    "2008": {"pension": 154, "other_postretirement": 33},
    "2009": {"pension": 166, "other_postretirement": 34},
    "2010-2014": {"pension": 1052, "other_postretirement": 193},
    "total": {"pension": 1772, "other_postretirement": 352},
}

# Extra years / categories to act as distractors ---------------------------
EXTRA_YEARS = ["2003", "2004", "2015", "2016"]
EXTRA_CATEGORIES = ["medical", "bonus", "termination"]

random.seed(42)  # deterministic noise


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop in reverse order to respect FKs
    cur.executescript(
        """
        DROP TABLE IF EXISTS espp_sales;
        DROP TABLE IF EXISTS benefit_payments;
        DROP TABLE IF EXISTS benefit_categories;
        DROP TABLE IF EXISTS benefit_years;
        """
    )

    cur.executescript(
        """
        CREATE TABLE benefit_years (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            label  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE benefit_categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE benefit_payments (
            year_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      INTEGER NOT NULL,
            PRIMARY KEY (year_id, category_id),
            FOREIGN KEY (year_id)     REFERENCES benefit_years(id),
            FOREIGN KEY (category_id) REFERENCES benefit_categories(id)
        );

        -- A completely unrelated table that may confuse an agent
        CREATE TABLE espp_sales (
            year               INTEGER PRIMARY KEY,
            shares_sold        INTEGER NOT NULL,
            avg_discount_price REAL    NOT NULL
        );
        """
    )
    conn.commit()


def _get_or_create(cur: sqlite3.Cursor, table: str, column: str, value: str) -> int:
    """Utility to obtain the primary-key id for a row with the given value,
    inserting a new row if it does not yet exist. Returns the id."""
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    res = cur.fetchone()
    if res:
        return res[0]
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?);", (value,))
    return cur.lastrowid


def populate_benefit_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # First, insert *all* year labels (core + extras) into benefit_years
    for y in list(BENEFIT_DATA_CORE.keys()) + EXTRA_YEARS:
        _get_or_create(cur, "benefit_years", "label", y)

    # Next, insert all categories (core + extras)
    for cat in ["pension", "other_postretirement"] + EXTRA_CATEGORIES:
        _get_or_create(cur, "benefit_categories", "name", cat)

    # Insert the core data (truth)
    for year_label, cat_dict in BENEFIT_DATA_CORE.items():
        year_id = _get_or_create(cur, "benefit_years", "label", year_label)
        for cat_name, amount in cat_dict.items():
            cat_id = _get_or_create(cur, "benefit_categories", "name", cat_name)
            cur.execute(
                "INSERT OR REPLACE INTO benefit_payments (year_id, category_id, amount) "
                "VALUES (?, ?, ?);",
                (year_id, cat_id, amount),
            )

    # Insert random (noise) records for the extra categories / years --------
    for year_label in EXTRA_YEARS:
        year_id = _get_or_create(cur, "benefit_years", "label", year_label)
        # Attach *all* categories (core + extras) with random amounts
        for cat_name in ["pension", "other_postretirement"] + EXTRA_CATEGORIES:
            cat_id = _get_or_create(cur, "benefit_categories", "name", cat_name)
            amount = random.randint(10, 500)
            cur.execute(
                "INSERT OR REPLACE INTO benefit_payments (year_id, category_id, amount) "
                "VALUES (?, ?, ?);",
                (year_id, cat_id, amount),
            )

    conn.commit()


def populate_espp_sales(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Populate from 2000 to current year with fabricated data
    this_year = datetime.now().year
    for yr in range(2000, this_year + 1):
        shares = random.randint(50_000, 600_000)
        avg_price = round(random.uniform(5.0, 20.0), 2)
        cur.execute(
            "INSERT INTO espp_sales (year, shares_sold, avg_discount_price) VALUES (?, ?, ?);",
            (yr, shares, avg_price),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_benefit_data(conn)
        populate_espp_sales(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
