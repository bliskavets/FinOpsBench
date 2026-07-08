import argparse
import os
import random
import sqlite3
from datetime import date


# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def fiscal_year_start(year: int):
    """Return (YYYY-MM-DD) string for the first day of the given fiscal year.

    For simplicity, we treat the fiscal year as the calendar year here – in a more
    realistic setting this could diverge (Oct–Sep, etc.)."""
    return f"{year}-01-01"


def fiscal_year_end(year: int):
    """Return (YYYY-MM-DD) string for the last day of the given fiscal year."""
    return f"{year}-12-31"


# -----------------------------------------------------------------------------
# Core generator
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create a *richer* synthetic finance database that extends the minimal one.

    The goal is to retain the crucial information (yearly advertising costs for
    2013–2015) while surrounding it with extra, potentially distracting, data so
    that tool-calling agents have to follow a non-trivial path to the answer.
    """

    # Ensure the target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove existing DB so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------
    # Schema definition
    # -------------------------

    # 1. Fiscal years reference table
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year           INTEGER PRIMARY KEY,
            start_date     TEXT    NOT NULL,
            end_date       TEXT    NOT NULL
        )
        """
    )

    # 2. Expense category master data
    cur.execute(
        """
        CREATE TABLE expense_categories (
            category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL
        )
        """
    )

    # 3. Fact table with yearly totals per category
    cur.execute(
        """
        CREATE TABLE yearly_expenses (
            expense_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER  NOT NULL,
            category_id    INTEGER  NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (year)        REFERENCES fiscal_years(year),
            FOREIGN KEY (category_id) REFERENCES expense_categories(category_id)
        )
        """
    )

    # 4. Optional quarterly breakdown (noise – not required to answer the task)
    cur.execute(
        """
        CREATE TABLE quarters (
            quarter_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL,
            quarter        INTEGER CHECK(quarter BETWEEN 1 AND 4),
            start_date     TEXT NOT NULL,
            end_date       TEXT NOT NULL,
            FOREIGN KEY (year) REFERENCES fiscal_years(year)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE quarterly_expenses (
            q_expense_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id     INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (quarter_id)  REFERENCES quarters(quarter_id),
            FOREIGN KEY (category_id) REFERENCES expense_categories(category_id)
        )
        """
    )

    # -------------------------
    # Populate dimension tables
    # -------------------------

    # Fiscal years – we add a wider span (2010–2017) to increase noise
    for yr in range(2010, 2018):
        cur.execute(
            "INSERT INTO fiscal_years (year, start_date, end_date) VALUES (?, ?, ?)",
            (yr, fiscal_year_start(yr), fiscal_year_end(yr)),
        )

    # Expense categories
    categories = [
        "Advertising Costs",
        "Research & Development",
        "Legal",
        "Distribution & Logistics",
        "IT & Infrastructure",
        "Miscellaneous",
    ]
    for name in categories:
        cur.execute("INSERT INTO expense_categories (name) VALUES (?)", (name,))

    # Helper: category_name -> id
    cur.execute("SELECT category_id, name FROM expense_categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # -------------------------
    # Insert yearly expenses
    # -------------------------

    # Known advertising costs for the task (in millions)
    adv_data = {2013: 235, 2014: 297, 2015: 324}

    # Insert advertising data for 2010-2017 – using synthetic values outside 2013-2015
    for yr in range(2010, 2018):
        if yr in adv_data:
            amt = adv_data[yr]
        else:
            # create plausible yet irrelevant values (between 200–400, excluding the exact ones)
            amt = random.choice([n for n in range(200, 401) if n not in adv_data.values()])
        cur.execute(
            """
            INSERT INTO yearly_expenses (year, category_id, amount_millions)
            VALUES (?, ?, ?)
            """,
            (yr, cat_id_map["Advertising Costs"], amt),
        )

    # Insert other categories with random values to add complexity
    for yr in range(2010, 2018):
        for cat in categories:
            if cat == "Advertising Costs":
                continue  # already inserted
            amt = random.randint(100, 800)  # millions
            cur.execute(
                "INSERT INTO yearly_expenses (year, category_id, amount_millions) VALUES (?, ?, ?)",
                (yr, cat_id_map[cat], amt),
            )

    # -------------------------
    # OPTIONAL: quarterly data (purely distractive)
    # -------------------------
    for yr in range(2010, 2018):
        for q in range(1, 5):
            # Create quarter row
            q_start = date(yr, 3 * (q - 1) + 1, 1).isoformat()
            q_end = date(yr, 3 * q, 28).isoformat()  # not exact – good enough
            cur.execute(
                "INSERT INTO quarters (year, quarter, start_date, end_date) VALUES (?, ?, ?, ?)",
                (yr, q, q_start, q_end),
            )
            quarter_id = cur.lastrowid
            # Insert expenses per category (coarse distribution from yearly values)
            for cat in categories:
                # find yearly amount to apportion (for simplicity: 25% per quarter)
                cur.execute(
                    "SELECT amount_millions FROM yearly_expenses WHERE year = ? AND category_id = ?",
                    (yr, cat_id_map[cat]),
                )
                yearly_total = cur.fetchone()[0]
                q_amount = int(round(yearly_total / 4.0))
                cur.execute(
                    "INSERT INTO quarterly_expenses (quarter_id, category_id, amount_millions) VALUES (?, ?, ?)",
                    (quarter_id, cat_id_map[cat], q_amount),
                )

    # Finalize
    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Entry-point CLI
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
