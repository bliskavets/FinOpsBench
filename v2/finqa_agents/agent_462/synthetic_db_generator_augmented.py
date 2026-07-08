import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
#  Synthetic database generator (augmented version)
# ---------------------------------------------------------------------------
#  The purpose of this generator is to create a richer environment than the
#  minimal one produced in ``synthetic_db_generator.py`` while *still*
#  retaining the information necessary to answer the target question:
#      «What was the percentage change in rental expenses from 2016 to 2017?»
#
#  The main difference is that, in this version, the total rental-expense
#  number is no longer stored directly as a single scalar value.  Instead it
#  is broken down by *category* (warehouse, truck, equipment, …) and by year.
#  The agent, therefore, will need to aggregate the per-category rows in order
#  to obtain the yearly totals before it can compute the percentage change.
#
#  We also add several distracting tables and rows that are **not** relevant
#  to the answer, thereby increasing the search space and the likelihood that
#  naïve strategies will go astray.
# ---------------------------------------------------------------------------

################################################################################
# 1.  SCHEMA DEFINITION
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: expense_categories
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            category_id     INTEGER PRIMARY KEY,
            name            TEXT    NOT NULL UNIQUE,
            is_rental       INTEGER NOT NULL DEFAULT 0   -- 1 = rental category
        );
        """
    )

    # ------------------------------------------------------------------
    # Table: yearly_expenses
    # ------------------------------------------------------------------
    # Holds *all* operating expenses (rental or not) broken down by year
    # and category.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_expenses (
            year            INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount_million  REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES expense_categories(category_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Legacy table kept for backward compatibility – *totals* will be
    # inserted purely as a convenience for anyone who wants a shortcut, but
    # **agents shouldn’t rely on its presence** because our augmented tools
    # deliberately avoid exposing it.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_expenses (
            year                INTEGER PRIMARY KEY,
            total_expense_mn    REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # A few additional distraction tables (irrelevant to the question).
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenues (
            year        INTEGER PRIMARY KEY,
            revenue_bn  REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            year            INTEGER PRIMARY KEY,
            capex_mn        REAL NOT NULL
        );
        """
    )

    conn.commit()

################################################################################
# 2.  DATA POPULATION
################################################################################

# Handy helper so we don’t fat-finger the hard-coded values.
RENTAL_BREAKDOWN = {
    # year: (warehouse, truck, equipment)  — amounts in millions USD
    2016: (80, 70, 62),    # sum = 212
    2017: (90, 80, 77),    # sum = 247
    2018: (110, 100, 90),  # sum = 300  (not needed for answer; realism only)
}

NON_RENTAL_CATEGORIES = [  # Will receive random values each year
    "Marketing Expense",
    "Salaries & Wages",
    "IT Infrastructure",
]


def populate_data(conn: sqlite3.Connection, rng: random.Random):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 2.1  Insert category master data
    # ------------------------------------------------------------------
    categories = [
        (1, "Warehouse Lease", 1),
        (2, "Truck Lease", 1),
        (3, "Equipment Lease", 1),
    ]

    next_cat_id = 4
    for name in NON_RENTAL_CATEGORIES:
        categories.append((next_cat_id, name, 0))
        next_cat_id += 1

    cur.executemany(
        "INSERT OR REPLACE INTO expense_categories(category_id, name, is_rental) VALUES (?, ?, ?);",
        categories,
    )

    # Map name → id for convenience
    cat_id_by_name = {row[1]: row[0] for row in categories}

    # ------------------------------------------------------------------
    # 2.2  Insert yearly expense data (both rental & non-rental)
    # ------------------------------------------------------------------
    yearly_rows = []

    # 2.2.1   Rental categories — deterministic values from RENTAL_BREAKDOWN
    for yr, (warehouse, truck, equip) in RENTAL_BREAKDOWN.items():
        yearly_rows.extend(
            [
                (yr, cat_id_by_name["Warehouse Lease"], warehouse),
                (yr, cat_id_by_name["Truck Lease"], truck),
                (yr, cat_id_by_name["Equipment Lease"], equip),
            ]
        )

    # 2.2.2   Non-rental categories — random but plausible numbers
    for yr in range(2015, 2020):
        for name in NON_RENTAL_CATEGORIES:
            amount = rng.uniform(50, 500)  # million USD
            yearly_rows.append((yr, cat_id_by_name[name], round(amount, 2)))

    cur.executemany(
        "INSERT OR REPLACE INTO yearly_expenses(year, category_id, amount_million) VALUES (?, ?, ?);",
        yearly_rows,
    )

    # ------------------------------------------------------------------
    # 2.3  Populate legacy rental_expenses totals (not used by augmented tools)
    # ------------------------------------------------------------------
    for yr, breakdown in RENTAL_BREAKDOWN.items():
        total = sum(float(x) for x in breakdown)
        cur.execute(
            "INSERT OR REPLACE INTO rental_expenses(year, total_expense_mn) VALUES (?, ?);",
            (yr, total),
        )

    # ------------------------------------------------------------------
    # 2.4  Fill distraction tables with arbitrary figures
    # ------------------------------------------------------------------
    for yr in range(2015, 2020):
        revenue = rng.uniform(10000, 20000) / 1000  # in *billions* for variety
        cur.execute(
            "INSERT OR REPLACE INTO revenues(year, revenue_bn) VALUES (?, ?);",
            (yr, round(revenue, 3)),
        )

        capex = rng.uniform(200, 800)
        cur.execute(
            "INSERT OR REPLACE INTO capital_expenditures(year, capex_mn) VALUES (?, ?);",
            (yr, round(capex, 1)),
        )

    conn.commit()

################################################################################
# 3.  ENTRY-POINT
################################################################################

def generate_db(output_path: Path, seed: int = 42):
    """Generate (or overwrite) the SQLite DB at *output_path*."""
    if output_path.exists():
        output_path.unlink()  # start from a clean slate each time
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_data(conn, rng)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for rental-expense task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))
