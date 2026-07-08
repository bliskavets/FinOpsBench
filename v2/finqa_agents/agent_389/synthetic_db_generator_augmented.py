import argparse
import sqlite3
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* synthetic SQLite database that still contains
all of the information required to determine the percentage change in
General & Administrative (G&A) expenses between 2011 and 2012, but
surrounds it with additional, potentially distracting data that is *not*
necessary for the goal.  The added complexity forces multi-hop reasoning
(category lookup ➜ expense lookup ➜ arithmetic) and makes the environment
more challenging for agentic models.

Schema
======
1. categories
   • category_id INTEGER PRIMARY KEY
   • name TEXT UNIQUE
   • description TEXT

2. fiscal_years
   • year INTEGER PRIMARY KEY  (e.g., 2010, 2011, …)
   • note TEXT                  (free-form description)

3. expenses
   • expense_id INTEGER PRIMARY KEY
   • year INTEGER  REFERENCES fiscal_years(year)
   • category_id INTEGER REFERENCES categories(category_id)
   • amount_million REAL        -- expense amount in millions of USD

4. expense_adjustments (Noise / decoy table)
   • adj_id INTEGER PRIMARY KEY
   • expense_id INTEGER REFERENCES expenses(expense_id)
   • adj_type TEXT              -- e.g., "accrual", "true-up"
   • adj_amount REAL            -- in millions
   • created_at TEXT            -- ISO timestamp

Only the *expenses* rows for the category "General and Administrative"
(2011: 43.1, 2012: 46.4) are relevant for answering the target question.
All other inserted rows/tables are filler to increase difficulty.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotent regeneration
    cur.executescript(
        """
        DROP TABLE IF EXISTS expense_adjustments;
        DROP TABLE IF EXISTS expenses;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS categories;
        """
    )

    # Create core tables
    cur.executescript(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE fiscal_years (
            year INTEGER PRIMARY KEY,
            note TEXT
        );

        CREATE TABLE expenses (
            expense_id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year),
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );

        -- Decoy table that is unnecessary for the correct answer
        CREATE TABLE expense_adjustments (
            adj_id INTEGER PRIMARY KEY,
            expense_id INTEGER NOT NULL,
            adj_type TEXT,
            adj_amount REAL,
            created_at TEXT,
            FOREIGN KEY(expense_id) REFERENCES expenses(expense_id)
        );
        """
    )
    conn.commit()


def seed_categories(conn: sqlite3.Connection):
    cur = conn.cursor()
    categories = [
        (1, "General and Administrative", "Corporate overhead and administration"),
        (2, "Marketing", "Advertising and promotional spend"),
        (3, "Research and Development", "Product research activities"),
        (4, "Sales", "Compensation and commissions for sales"),
        (5, "Interest Expense", "Cost of servicing debt"),
    ]
    cur.executemany("INSERT INTO categories(category_id, name, description) VALUES (?, ?, ?);", categories)
    conn.commit()


def seed_fiscal_years(conn: sqlite3.Connection, years=range(2010, 2015)):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO fiscal_years(year, note) VALUES (?, ?);",
        [(y, f"Fiscal year {y}") for y in years],
    )
    conn.commit()


def seed_expenses(conn: sqlite3.Connection):
    """Insert core and decoy expense rows."""
    cur = conn.cursor()

    # Essential G&A data
    essential_rows = [
        # expense_id, year, category_id, amount
        (1001, 2011, 1, 43.1),
        (1002, 2012, 1, 46.4),
    ]

    # Generate noisy / irrelevant expenses for other categories & years
    expense_id_counter = 2000
    random.seed(42)
    for year in range(2010, 2015):
        for cat_id in (2, 3, 4, 5):  # exclude G&A so as not to collide with essential rows
            expense_id_counter += 1
            amount = round(random.uniform(10.0, 200.0), 1)
            essential_rows.append((expense_id_counter, year, cat_id, amount))

    cur.executemany(
        "INSERT INTO expenses(expense_id, year, category_id, amount_million) VALUES (?, ?, ?, ?);",
        essential_rows,
    )
    conn.commit()


def seed_expense_adjustments(conn: sqlite3.Connection):
    """Purely for noise; not used in the answer path."""
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    adjustments = []

    # Create bogus adjustments for some expense rows
    for expense_id in range(2001, 2020):
        adjustments.append(
            (
                None,  # autoincrement adj_id
                expense_id,
                random.choice(["accrual", "true-up", "reclass"]),
                round(random.uniform(-5.0, 5.0), 2),
                now,
            )
        )

    cur.executemany(
        "INSERT INTO expense_adjustments(expense_id, adj_type, adj_amount, created_at) VALUES (?, ?, ?, ?);",
        [a[1:] for a in adjustments],
    )
    conn.commit()


def create_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)

    create_tables(conn)
    seed_categories(conn)
    seed_fiscal_years(conn)
    seed_expenses(conn)
    seed_expense_adjustments(conn)

    conn.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file.")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
