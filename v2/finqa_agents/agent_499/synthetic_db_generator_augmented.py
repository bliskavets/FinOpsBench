import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer / noisier SQLite database that still contains all of the
information required to compute the share of non-cash expense (depreciation) in
2014 total operating expenses, but scatters that information across multiple
normalized tables and adds plenty of distractors.

Schema (ER-style)
=================
1. years
   • id                INTEGER  PK AUTOINCREMENT
   • fiscal_year       INTEGER  UNIQUE            -- e.g. 2014

2. expense_categories
   • id                INTEGER  PK AUTOINCREMENT
   • name              TEXT     UNIQUE            -- e.g. "depreciation"
   • is_non_cash       INTEGER  NOT NULL          -- 1 if the category is considered non-cash (depreciation, amortisation)

3. expenses
   • id                INTEGER  PK AUTOINCREMENT
   • year_id           INTEGER  FK -> years(id)
   • category_id       INTEGER  FK -> expense_categories(id)
   • amount_millions   REAL     NOT NULL          -- dollar amount in millions

4. total_operating_expenses
   • year_id           INTEGER  PK / FK -> years(id)
   • total_amount_millions  REAL NOT NULL

Data population strategy
========================
• Populate a handful of fiscal years (2012-2016) with TOTAL operating expense.
• Populate many expense categories for each year, including several that are
  irrelevant ("marketing", "legal", "interest", etc.) so an agent must pick the
  right one ("depreciation").
• Flag depreciation as non-cash via `is_non_cash=1`. All other categories get 0.
"""


def exec_script(cursor: sqlite3.Cursor, script: str):
    """Utility: execute multiple SQL statements separated by `;`."""
    for stmt in [s.strip() for s in script.split(";") if s.strip()]:
        cursor.execute(stmt)


# ---------------------------------------------------------------------------
# Synthetic raw data (hard-coded for determinism & reproducibility)
# ---------------------------------------------------------------------------
FISCAL_YEARS: List[int] = [2012, 2013, 2014, 2015, 2016]

# "name", is_non_cash flag (1/0)
CATEGORIES: List[Tuple[str, int]] = [
    ("compensation and benefits", 0),
    ("fuel", 0),
    ("purchased services and materials", 0),
    ("depreciation", 1),  # <- non-cash expense of interest
    ("equipment and other rents", 0),
    ("other", 0),
    # extra distractors unrelated to the operating expense disclosure
    ("marketing", 0),
    ("legal", 0),
    ("interest", 0),
]

# Expense matrix (category → year → amount)
# Only a subset is filled; missing tuples will be ignored.
EXPENSE_AMOUNT_LOOKUP = {
    ("depreciation", 2012): 1760,
    ("depreciation", 2013): 1777,
    ("depreciation", 2014): 1904,  # <- needed for answer
    ("depreciation", 2015): 1950,
    ("depreciation", 2016): 1985,
    # Some random filler amounts for other categories / years
    ("compensation and benefits", 2014): 5076,
    ("fuel", 2014): 3539,
    ("purchased services and materials", 2014): 2558,
    ("equipment and other rents", 2014): 1234,
    ("other", 2014): 924,
    # add distractors in other years
    ("marketing", 2014): 580,
    ("legal", 2014): 105,
    ("interest", 2014): 250,
}

# Total operating expense per year (only figures needed + distractors)
TOTAL_EXPENSES = {
    2012: 14181,
    2013: 14517,
    2014: 15235,  # <- needed for answer
    2015: 15892,
    2016: 16010,
}


# ---------------------------------------------------------------------------
# Generation routine
# ---------------------------------------------------------------------------

def create_augmented_db(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Schema creation
    # ---------------------------------------------------------------------
    schema_ddl = """
    CREATE TABLE years (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year INTEGER UNIQUE NOT NULL
    );

    CREATE TABLE expense_categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        is_non_cash INTEGER NOT NULL CHECK (is_non_cash IN (0,1))
    );

    CREATE TABLE expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        amount_millions REAL NOT NULL,
        FOREIGN KEY(year_id) REFERENCES years(id),
        FOREIGN KEY(category_id) REFERENCES expense_categories(id)
    );

    CREATE TABLE total_operating_expenses (
        year_id INTEGER PRIMARY KEY,
        total_amount_millions REAL NOT NULL,
        FOREIGN KEY(year_id) REFERENCES years(id)
    );
    """
    exec_script(cur, schema_ddl)

    # ---------------------------------------------------------------------
    # 2. Populate years & categories
    # ---------------------------------------------------------------------
    cur.executemany("INSERT INTO years (fiscal_year) VALUES (?);", [(y,) for y in FISCAL_YEARS])
    cur.executemany(
        "INSERT INTO expense_categories (name, is_non_cash) VALUES (?, ?);",
        CATEGORIES,
    )

    # Helper mappings for foreign-key insertion
    cur.execute("SELECT id, fiscal_year FROM years;")
    year_id_of = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM expense_categories;")
    cat_id_of = {row[1]: row[0] for row in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Populate per-category expenses
    # ---------------------------------------------------------------------
    expense_rows = []
    for (cat, yr), amt in EXPENSE_AMOUNT_LOOKUP.items():
        if yr not in year_id_of or cat not in cat_id_of:
            continue  # should not happen but safe-guard
        expense_rows.append((year_id_of[yr], cat_id_of[cat], amt))

    cur.executemany(
        "INSERT INTO expenses (year_id, category_id, amount_millions) VALUES (?, ?, ?);",
        expense_rows,
    )

    # ---------------------------------------------------------------------
    # 4. Populate total operating expenses
    # ---------------------------------------------------------------------
    total_rows = [(year_id_of[yr], amt) for yr, amt in TOTAL_EXPENSES.items() if yr in year_id_of]
    cur.executemany(
        "INSERT INTO total_operating_expenses (year_id, total_amount_millions) VALUES (?, ?);",
        total_rows,
    )

    # Commit & close
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to be generated.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
