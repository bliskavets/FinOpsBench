import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py

Creates a richer / harder SQLite schema for the severance-expense scenario.
The core facts (severance & other benefits expense for fiscal-years 2015 and
2016) are now distributed over several related tables instead of the single
flat table used in the basic version.  Extra, irrelevant data is injected to
increase the search space and make naïve strategies more error-prone.

Final DB file (by default): synthetic_finance.db
"""

# ---------------------------------------------------------------------------
# Helpers --------------------------------------------------------------------
# ---------------------------------------------------------------------------

def execute_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Simple wrapper with REPLACE semantics to be idempotent."""
    cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Schema ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    # Normalised modelling of expenses split by category, segment and year.
    cur.executescript(
        """
        -- --- Reference / dimension tables ---------------------------------
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS segments (
            segment_id  INTEGER PRIMARY KEY,
            segment_name TEXT NOT NULL,
            region       TEXT
        );

        CREATE TABLE IF NOT EXISTS expense_categories (
            cat_id        INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );

        -- --- Fact table ----------------------------------------------------
        CREATE TABLE IF NOT EXISTS expense_fact (
            fact_id  INTEGER PRIMARY KEY,
            year_id  INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            cat_id   INTEGER NOT NULL,
            amount   REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id),
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY(cat_id) REFERENCES expense_categories(cat_id)
        );

        -- Create a small index to speed up category-year look-ups
        CREATE INDEX IF NOT EXISTS idx_expense_year_cat ON expense_fact(year_id, cat_id);
        """
    )


# ---------------------------------------------------------------------------
# Populate reference tables ---------------------------------------------------
# ---------------------------------------------------------------------------

def populate_reference_tables(cur: sqlite3.Cursor):
    fiscal_year_rows = [
        (1, 2014),
        (2, 2015),
        (3, 2016),
        (4, 2017),  # noise
    ]

    segment_rows = [
        (1, "Industrial Gases 2013 Americas", "Americas"),
        (2, "Industrial Gases 2013 EMEA", "EMEA"),
        (3, "Industrial Gases 2013 Asia", "Asia"),
        (4, "Industrial Gases 2013 Global", "Global"),
        (5, "Materials Technologies", "Global"),
        (6, "Corporate and Other", "Global"),
    ]

    category_rows = [
        (1, "Severance and Other Benefits"),
        (2, "Asset and Contract Actions"),
        (3, "Marketing Expense"),  # Irrelevant noise
    ]

    execute_many(cur, "INSERT OR REPLACE INTO fiscal_years VALUES (?, ?);", fiscal_year_rows)
    execute_many(cur, "INSERT OR REPLACE INTO segments VALUES (?, ?, ?);", segment_rows)
    execute_many(cur, "INSERT OR REPLACE INTO expense_categories VALUES (?, ?);", category_rows)


# ---------------------------------------------------------------------------
# Populate fact table ---------------------------------------------------------
# ---------------------------------------------------------------------------

def populate_expense_fact(cur: sqlite3.Cursor):
    # Helper dicts for FK lookup
    year_id = {row[1]: row[0] for row in cur.execute("SELECT year_id, fiscal_year FROM fiscal_years;")}
    seg_id = {row[1]: row[0] for row in cur.execute("SELECT segment_id, segment_name FROM segments;")}
    cat_id = {row[1]: row[0] for row in cur.execute("SELECT cat_id, category_name FROM expense_categories;")}

    rows: List[Tuple] = []

    # --- Severance & other benefits (the numbers that matter) ---------------
    # 2015 details (sum to 207.7)
    sev2015 = {
        "Industrial Gases 2013 Americas": 31.7,
        "Industrial Gases 2013 EMEA": 52.2,
        "Industrial Gases 2013 Asia": 10.3,
        "Industrial Gases 2013 Global": 37.0,
        "Materials Technologies": 27.6,
        "Corporate and Other": 48.9,
    }
    for seg_name, amount in sev2015.items():
        rows.append((year_id[2015], seg_id[seg_name], cat_id["Severance and Other Benefits"], amount))

    # 2016 details (sum to 33.9)
    sev2016 = {
        "Industrial Gases 2013 Americas": 18.9,
        "Industrial Gases 2013 EMEA": 15.0,
    }
    for seg_name, amount in sev2016.items():
        rows.append((year_id[2016], seg_id[seg_name], cat_id["Severance and Other Benefits"], amount))

    # 2014 severance (noise but consistent with narrative – 12.7 total)
    sev2014 = {
        "Industrial Gases 2013 Americas": 2.9,
        "Industrial Gases 2013 EMEA": 3.1,
        "Industrial Gases 2013 Asia": 1.5,
        "Industrial Gases 2013 Global": 1.5,
        "Materials Technologies": 1.6,
        "Corporate and Other": 2.1,
    }
    for seg_name, amount in sev2014.items():
        rows.append((year_id[2014], seg_id[seg_name], cat_id["Severance and Other Benefits"], amount))

    # --- Irrelevant categories (distractors) --------------------------------
    # Asset & contract actions for 2015 (55.8 total)
    asset2015 = {
        "Corporate and Other": 40.0,
        "Materials Technologies": 15.8,
    }
    for seg_name, amount in asset2015.items():
        rows.append((year_id[2015], seg_id[seg_name], cat_id["Asset and Contract Actions"], amount))

    # Marketing expense for 2016 (noise)
    rows.append((year_id[2016], seg_id["Materials Technologies"], cat_id["Marketing Expense"], 99.9))

    execute_many(
        cur,
        "INSERT INTO expense_fact (year_id, segment_id, cat_id, amount) VALUES (?, ?, ?, ?);",
        rows,
    )


# ---------------------------------------------------------------------------
# Main entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_reference_tables(cur)
    populate_expense_fact(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for severance-expense task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite DB that will be generated / overwritten.",
    )
    args = parser.parse_args()

    main(args.output)
