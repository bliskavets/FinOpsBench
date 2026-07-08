import argparse
import os
import sqlite3
from random import randint, uniform, seed

"""
synthetic_db_generator_augmented.py
------------------------------------------------------
This *augmented* database generator builds on the simple schema
used in the first stages of the task but makes the environment
noticeably more complex.  The information required to answer the
question – yearly R&D expenses for 2012 and 2013 – is still
present, yet it is now buried inside multiple relational tables
and quarter-level granularity.

Schema (overview)
=================
1. departments
   id   INTEGER  PRIMARY KEY
   name TEXT     UNIQUE

2. expense_categories (not strictly needed for the answer but adds noise)
   id         INTEGER PRIMARY KEY
   category   TEXT    UNIQUE

3. dept_quarterly_expenses
   year            INTEGER                -- fiscal year
   quarter         INTEGER                -- 1–4
   department_id   INTEGER                -- FK → departments.id
   category_id     INTEGER                -- FK → expense_categories.id
   amount_million  REAL                   -- expense value (USD millions)
   PRIMARY KEY (year, quarter, department_id, category_id)

Key facts for the correct answer
--------------------------------
• department_id for "Research and Development"  == 1
• category_id   for "Total" (department total) == 1
• Sum of the four quarters for (year=2012, dept=1, cat=1) = 104.0
• Sum of the four quarters for (year=2013, dept=1, cat=1) = 85.0

All other rows / tables are decoys meant to increase the search
space for an agentic model.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Deterministic pseudo-random noise so that regeneration yields identical DB
# ---------------------------------------------------------------------------
seed(42)

# ---------------------------------------------------------------------------
# Pre-defined core data needed for the answer
# ---------------------------------------------------------------------------
DEPARTMENTS = [
    (1, "Research and Development"),
    (2, "Marketing"),
    (3, "Operations"),
    (4, "General and Administrative"),
]

EXPENSE_CATEGORIES = [
    (1, "Total"),        # department total – the values we actually care about
    (2, "Travel"),
    (3, "Training"),
    (4, "Supplies"),
]

# R&D quarterly splits that sum to the official figures
RND_QUARTERS_2012 = [26.0, 25.0, 27.0, 26.0]   # Σ = 104
RND_QUARTERS_2013 = [20.0, 22.0, 21.0, 22.0]   # Σ = 85

# For 2014 we include data as additional distraction
RND_QUARTERS_2014 = [21.5, 22.0, 21.0, 21.5]   # Σ = 86

YEARS = [2012, 2013, 2014]
QUARTERS = [1, 2, 3, 4]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _generate_noise_value():
    """Return a random expense value between 10 and 150 (millions)."""
    return round(uniform(10.0, 150.0), 1)


def build_database(db_path: str = DEFAULT_DB_PATH):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    # (Re)create database
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables if present
    cur.executescript(
        """
        DROP TABLE IF EXISTS dept_quarterly_expenses;
        DROP TABLE IF EXISTS expense_categories;
        DROP TABLE IF EXISTS departments;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE departments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expense_categories (
            id       INTEGER PRIMARY KEY,
            category TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dept_quarterly_expenses (
            year           INTEGER NOT NULL,
            quarter        INTEGER CHECK (quarter BETWEEN 1 AND 4),
            department_id  INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            amount_million REAL    NOT NULL,
            PRIMARY KEY (year, quarter, department_id, category_id),
            FOREIGN KEY (department_id) REFERENCES departments(id),
            FOREIGN KEY (category_id)   REFERENCES expense_categories(id)
        );
        """
    )

    # Populate lookup tables
    cur.executemany("INSERT INTO departments(id, name) VALUES (?, ?);", DEPARTMENTS)
    cur.executemany(
        "INSERT INTO expense_categories(id, category) VALUES (?, ?);",
        EXPENSE_CATEGORIES,
    )

    # --------------------------------------------------------------------
    # Insert QUARTERLY data for each department / category / year
    # --------------------------------------------------------------------
    
    # 1. Insert TRUE R&D totals for categories.id == 1 ("Total")
    for q, val in enumerate(RND_QUARTERS_2012, start=1):
        cur.execute(
            """
            INSERT INTO dept_quarterly_expenses
            (year, quarter, department_id, category_id, amount_million)
            VALUES (?,?,?,?,?);
            """,
            (2012, q, 1, 1, val),
        )

    for q, val in enumerate(RND_QUARTERS_2013, start=1):
        cur.execute(
            "INSERT INTO dept_quarterly_expenses VALUES (?,?,?,?,?);",
            (2013, q, 1, 1, val),
        )

    for q, val in enumerate(RND_QUARTERS_2014, start=1):
        cur.execute(
            "INSERT INTO dept_quarterly_expenses VALUES (?,?,?,?,?);",
            (2014, q, 1, 1, val),
        )

    # 2. Add a variety of decoy data: other departments, other categories, etc.
    for year in YEARS:
        for quarter in QUARTERS:
            for dept_id, _ in DEPARTMENTS:
                for cat_id, _ in EXPENSE_CATEGORIES:
                    # Skip rows we have already inserted (R&D totals)
                    if dept_id == 1 and cat_id == 1:
                        continue
                    # Roughly 80% probability we insert a decoy row to make
                    # the database non-dense but plausible.
                    if randint(0, 4) == 0:
                        continue  # leave sparse for realism
                    decoy_value = _generate_noise_value()
                    cur.execute(
                        "INSERT INTO dept_quarterly_expenses VALUES (?,?,?,?,?);",
                        (year, quarter, dept_id, cat_id, decoy_value),
                    )

    conn.commit()
    conn.close()

    print(f"Augmented synthetic database created at {db_path}")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database should be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)