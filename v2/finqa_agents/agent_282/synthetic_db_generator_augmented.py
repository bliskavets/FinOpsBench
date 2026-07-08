import argparse
import sqlite3
import os
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a more elaborate SQLite database to hold information about
various expense categories (including contingent rent) across multiple fiscal
years and reporting periods (quarterly as well as full-year summaries).  The
additional structure and extra, irrelevant data are intended to increase the
reasoning hops an agent has to perform in order to obtain the figures needed
for the final answer.

Schema (DDL)
============
expense_category
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE NOT NULL
    description     TEXT

fiscal_year
    id              INTEGER PRIMARY KEY
    calendar_year   INTEGER UNIQUE NOT NULL
    start_date      TEXT      -- ISO date string (YYYY-MM-DD)
    end_date        TEXT

expense
    id              INTEGER PRIMARY KEY
    category_id     INTEGER NOT NULL  REFERENCES expense_category(id)
    fiscal_year_id  INTEGER NOT NULL  REFERENCES fiscal_year(id)
    period          TEXT NOT NULL     -- e.g. 'Q1', 'Q2', 'Q3', 'Q4', 'FY'
    amount_millions REAL NOT NULL     -- amount expressed in millions USD
    currency        TEXT NOT NULL     -- always 'USD' for now (kept for noise)

Several distracting rows are added that are not needed for the answer
(base_rent, maintenance, marketing, etc.) as well as extra years outside the
2010-2011 range.  The quarterly rows *for the relevant years* must be summed by
an agent (or tool) to reproduce the annual contingent rent amounts.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS expense_category (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS fiscal_year (
            id INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL,
            start_date TEXT,
            end_date TEXT
        );

        CREATE TABLE IF NOT EXISTS expense (
            id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            period TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            currency TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES expense_category(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );
        """
    )
    conn.commit()


def seed_categories(conn: sqlite3.Connection):
    categories = [
        (1, "contingent_rent", "Variable rent expense dependent on usage or performance"),
        (2, "base_rent", "Fixed portion of operating lease payments"),
        (3, "maintenance", "Facility maintenance costs"),
        (4, "marketing", "General marketing and sponsorship payments"),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO expense_category (id, name, description) VALUES (?, ?, ?);",
        categories,
    )
    conn.commit()


def seed_fiscal_years(conn: sqlite3.Connection):
    years_data = []
    for yr in range(2008, 2014):
        years_data.append(
            (yr - 2007, yr, f"{yr}-01-01", f"{yr}-12-31")
        )
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year (id, calendar_year, start_date, end_date) VALUES (?,?,?,?);",
        years_data,
    )
    conn.commit()


def seed_expenses(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper: quick lookup for category_id and fiscal_year_id
    cat_id = {
        row[0]: row[1] for row in cur.execute("SELECT name, id FROM expense_category;")
    }
    year_id = {
        row[0]: row[1] for row in cur.execute("SELECT calendar_year, id FROM fiscal_year;")
    }

    expense_rows = []

    # --- Contingent rent quarterly data ---
    # 2010 total = 2.0  (Q1 0.40, Q2 0.50, Q3 0.55, Q4 0.55)
    quarters_2010 = [0.40, 0.50, 0.55, 0.55]
    for idx, amt in enumerate(quarters_2010, start=1):
        expense_rows.append(
            (cat_id["contingent_rent"], year_id[2010], f"Q{idx}", amt, "USD")
        )
    # Annual FY row added for noise (value intentionally *not* equal to sum; agent should rely on quarters or a dedicated tool)  
    expense_rows.append((cat_id["contingent_rent"], year_id[2010], "FY", 1.9, "USD"))

    # 2011 total = 3.6  (Q1 0.80, Q2 0.90, Q3 0.95, Q4 0.95)
    quarters_2011 = [0.80, 0.90, 0.95, 0.95]
    for idx, amt in enumerate(quarters_2011, start=1):
        expense_rows.append(
            (cat_id["contingent_rent"], year_id[2011], f"Q{idx}", amt, "USD")
        )
    # Mismatching FY summary again for noise
    expense_rows.append((cat_id["contingent_rent"], year_id[2011], "FY", 3.3, "USD"))

    # --- Distracting categories & extra years (not needed for answer) ---
    import random
    random.seed(42)
    for yr in range(2008, 2014):
        for cat in ("base_rent", "maintenance", "marketing"):
            for period in ("Q1", "Q2", "Q3", "Q4"):
                amount = round(random.uniform(1.0, 5.0), 2)
                expense_rows.append((cat_id[cat], year_id[yr], period, amount, "USD"))
            # Correct FY sums for these distracting categories
            fy_amount = sum(
                amt for _, yid, p, amt, _ in expense_rows
                if yid == year_id[yr] and p.startswith("Q") and _ == cat_id[cat]
            )
            expense_rows.append((cat_id[cat], year_id[yr], "FY", round(fy_amount, 2), "USD"))

    # Insert all rows
    cur.executemany(
        """INSERT INTO expense (category_id, fiscal_year_id, period, amount_millions, currency)
            VALUES (?,?,?,?,?);""",
        expense_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with extra complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite database file.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    if os.path.dirname(args.output):
        os.makedirs(os.path.dirname(args.output), exist_ok=True)

    # Overwrite existing database, if any
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_categories(conn)
        seed_fiscal_years(conn)
        seed_expenses(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
