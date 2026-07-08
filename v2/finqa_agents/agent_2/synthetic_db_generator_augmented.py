import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite database that models the airline-fuel scenario in a
more granular fashion than the original generator.  The schema now captures

* individual *expense categories* (fuel, labour, maintenance, etc.)
* yearly *totals* of operating expenses
* detailed *fuel statistics* (gallons burned and average price per gallon)

The correct answer (total operating expenses for 2018) is still present but is
now reachable only after navigating multiple tables.
"""

###############################################################################
# CLI helpers
###############################################################################

def _parse_args():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument("--db_path", help="Path where the DB will be saved")
    parser.add_argument("--output", help="Alias for --db_path (back-compat)")
    return parser.parse_args()

###############################################################################
# Schema creation
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # --- dimensional tables --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
        """
    )

    # --- fact tables ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            year        INTEGER,
            category_id INTEGER,
            amount_mil  REAL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year)        REFERENCES years(year),
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_expense_summary (
            year                         INTEGER PRIMARY KEY,
            total_operating_expense_mil  REAL,
            FOREIGN KEY (year) REFERENCES years(year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_stats (
            year                     INTEGER PRIMARY KEY,
            gallons                  INTEGER,
            avg_price_per_gallon_usd REAL,
            FOREIGN KEY (year) REFERENCES years(year)
        );
        """
    )

    conn.commit()

###############################################################################
# Data generation helpers
###############################################################################

def _insert_categories(cur, categories: List[str]) -> None:
    cur.executemany(
        "INSERT OR IGNORE INTO expense_categories(name) VALUES (?)",
        [(c,) for c in categories],
    )


def _category_id(cur, category_name: str) -> int:
    (cid,) = cur.execute(
        "SELECT id FROM expense_categories WHERE name = ?", (category_name,)
    ).fetchone()
    return cid


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Dimension tables
    # ---------------------------------------------------------------------
    years = [2014, 2015, 2016, 2017, 2018]
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?)", [(y,) for y in years])

    categories = ["Fuel", "Labour", "Maintenance", "Other"]
    _insert_categories(cur, categories)

    # ---------------------------------------------------------------------
    # 2. Fact tables – populate *real* data (2016-2018) + distractors
    # ---------------------------------------------------------------------

    # Helper to write one year worth of expenses
    def insert_expense_row(year: int, cat: str, amount: float):
        cur.execute(
            """
            INSERT OR REPLACE INTO expenses(year, category_id, amount_mil)
            VALUES (?, ?, ?)
            """,
            (year, _category_id(cur, cat), amount),
        )

    # ---   DATA THAT MATTERS  -------------------------------------------
    real_rows: List[Tuple[int, float, float]] = [
        # year, fuel_expense, percent_of_total (for info only)
        (2016, 6180, 17.6),
        (2017, 7510, 19.6),
        (2018, 9896, 23.6),
    ]

    for year, fuel_expense, pct in real_rows:
        # Total derived from formula (stored for quick access by specialised
        # tools but *not* required – an agent can re-compute it as an
        # alternative path).
        total_operating = round(fuel_expense / (pct / 100.0), 2)

        # Insert summary row
        cur.execute(
            """
            INSERT OR REPLACE INTO operating_expense_summary(year, total_operating_expense_mil)
            VALUES (?, ?)
            """,
            (year, total_operating),
        )

        # Insert detailed expense breakdown (ensuring sums == total)
        # Distribute remainder across categories to look realistic
        if year == 2016:
            labour, maintenance = 15000, 5000
        elif year == 2017:
            labour, maintenance = 16000, 6000
        else:  # 2018
            labour, maintenance = 18000, 7000

        other = round(total_operating - (fuel_expense + labour + maintenance), 2)

        insert_expense_row(year, "Fuel", fuel_expense)
        insert_expense_row(year, "Labour", labour)
        insert_expense_row(year, "Maintenance", maintenance)
        insert_expense_row(year, "Other", other)

    # ---   DISTRACTOR YEARS (2014-15)  ----------------------------------
    # Values chosen arbitrarily; they have *no* bearing on the correct answer.
    distractor_totals = {
        2014: 38000.0,
        2015: 39500.0,
    }
    for year, total in distractor_totals.items():
        cur.execute(
            "INSERT OR REPLACE INTO operating_expense_summary VALUES (?, ?)",
            (year, total),
        )
        insert_expense_row(year, "Fuel", total * 0.20)  # 20% fuel cost
        insert_expense_row(year, "Labour", total * 0.45)
        insert_expense_row(year, "Maintenance", total * 0.10)
        insert_expense_row(year, "Other", total * 0.25)

    # ---------------------------------------------------------------------
    # 3. Fuel statistics table
    # ---------------------------------------------------------------------
    fuel_stats_rows = [
        (2016, 4347, 1.42),
        (2017, 4352, 1.73),
        (2018, 4447, 2.23),
        # some random historic numbers
        (2015, 4300, 1.55),
        (2014, 4280, 1.90),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fuel_stats(year, gallons, avg_price_per_gallon_usd) VALUES (?, ?, ?)",
        fuel_stats_rows,
    )

    conn.commit()

###############################################################################
# Main entry-point
###############################################################################

def main():
    args = _parse_args()
    db_path = args.db_path or args.output or "synthetic_finance.db"

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    main()
