import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a *richer* SQLite database for the stock-based-compensation scenario.  The
schema is deliberately more elaborate than strictly necessary so that solving
our target question (percentage of stock-based compensation represented by
stock options in 2018) requires navigating multiple tables and ignoring
irrelevant noise.

Schema overview
===============
1. years
   ─────
   year            INTEGER PRIMARY KEY

2. compensation_categories
   ───────────────
   category_id     INTEGER PRIMARY KEY AUTOINCREMENT
   name            TEXT    UNIQUE NOT NULL       -- e.g. "stock_options"
   classification  TEXT    NOT NULL              -- "stock_based", "cash", …

3. yearly_compensation
   ────────────────
   year            INTEGER NOT NULL REFERENCES years(year)
   category_id     INTEGER NOT NULL REFERENCES compensation_categories(category_id)
   amount          REAL    NOT NULL              -- dollar amount (millions, etc.)
   PRIMARY KEY (year, category_id)

4. employee_compensation  (completely unnecessary for the answer – pure noise)
   ──────────────────────
   emp_id          INTEGER NOT NULL
   year            INTEGER NOT NULL
   category_id     INTEGER NOT NULL
   amount          REAL    NOT NULL

The crucial data live in *yearly_compensation* for the three stock-based
categories.  For 2018 we choose values so that:
      stock_options = 9
           rsus     = 35
           espp     = 6
      total stock-based = 50 → stock_options / total = 18 %

Extra years (2015-2019), extra categories and per-employee rows are inserted to
increase the search space and add plausible distraction.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS employee_compensation;
        DROP TABLE IF EXISTS yearly_compensation;
        DROP TABLE IF EXISTS compensation_categories;
        DROP TABLE IF EXISTS years;

        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE compensation_categories (
            category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            classification TEXT NOT NULL   -- e.g. 'stock_based', 'cash', 'benefits'
        );

        CREATE TABLE yearly_compensation (
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year)        REFERENCES years(year),
            FOREIGN KEY (category_id) REFERENCES compensation_categories(category_id)
        );

        CREATE TABLE employee_compensation (
            emp_id      INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (year)        REFERENCES years(year),
            FOREIGN KEY (category_id) REFERENCES compensation_categories(category_id)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor):
    # Years 2015-2019
    years = list(range(2015, 2020))
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in years])

    # Compensation categories
    categories: List[Tuple[str, str]] = [
        ("stock_options", "stock_based"),
        ("rsus",           "stock_based"),
        ("espp",           "stock_based"),
        ("cash_bonus",     "cash"),
        ("pension_contrib","benefits"),
    ]
    cur.executemany(
        "INSERT INTO compensation_categories(name, classification) VALUES (?, ?)",
        categories,
    )

    # Helper – obtain category_id from name
    cur.execute("SELECT name, category_id FROM compensation_categories")
    cat_id = {name: cid for name, cid in cur.fetchall()}

    # Insert yearly aggregated compensation ------------------------------------------------
    def add(year: int, cat_name: str, amount: float):
        cur.execute(
            "INSERT INTO yearly_compensation(year, category_id, amount) VALUES (?, ?, ?)",
            (year, cat_id[cat_name], amount),
        )

    # We craft 2018 numbers to yield the 18 % answer.
    add(2018, "stock_options",  9)
    add(2018, "rsus",          35)
    add(2018, "espp",           6)
    add(2018, "cash_bonus",    22)   # noise
    add(2018, "pension_contrib",10)  # noise

    # Other years – random-ish but deterministic values for reproducibility.
    random.seed(42)
    for year in (2015, 2016, 2017, 2019):
        add(year, "stock_options",   random.randint(5, 10))
        add(year, "rsus",            random.randint(25, 40))
        add(year, "espp",            random.randint(4, 8))
        add(year, "cash_bonus",      random.randint(15, 25))
        add(year, "pension_contrib", random.randint(8, 12))

    # Insert per-employee rows (purely to bloat DB) ---------------------------------------
    employees = range(1, 51)  # 50 employees
    for emp_id in employees:
        for year in years:
            # each employee gets between 0-3 compensation entries per year
            for cat_name in random.sample(["stock_options", "rsus", "espp", "cash_bonus", "pension_contrib"], k=random.randint(1, 3)):
                amount = round(random.uniform(0.01, 0.5), 2)  # small dollar amounts
                cur.execute(
                    "INSERT INTO employee_compensation(emp_id, year, category_id, amount) VALUES (?, ?, ?, ?)",
                    (emp_id, year, cat_id[cat_name], amount),
                )

###############################################################################
# Build DB                                                                    #
###############################################################################

def build_database(db_path: str = "synthetic_finance.db") -> None:
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    _create_schema(cur)
    _insert_reference_data(cur)

    con.commit()
    con.close()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path where the SQLite DB will be written (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
