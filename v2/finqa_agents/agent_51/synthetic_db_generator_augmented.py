import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

"""
-------------------------------------------------------------------------------
Synthetic DB Generator (augmented version)
-------------------------------------------------------------------------------
This script creates a substantially richer SQLite database than the minimal
version used in the simple environment.  Additional tables, categories and
metrics are introduced so that an agent must reason through more layers of
abstraction to retrieve the numbers required by the task.

Schema overview (only the most relevant tables are documented):

1. expense_categories
   • id               INTEGER  PK
   • name             TEXT     UNIQUE – human-readable category name
   • is_operating     INTEGER  1⇢operating / 0⇢non-operating (noise column)

2. yearly_expenses
   • id               INTEGER  PK
   • year             INTEGER  Fiscal year (four digits)
   • category_id      INTEGER  FK→expense_categories(id)
   • amount_millions  REAL     Expense amount in millions of USD
   • source           TEXT     Free-text field explaining where the number
                               comes from (unused by the correct plan; adds
                               noise).

3. quarterly_expenses  (pure distraction – data duplicates yearly figures but
                        at the quarter granularity plus random jitter)

4. lease_payments_schedule (irrelevant for the question, yet plausible noise)
-------------------------------------------------------------------------------
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

OPERATING_CATEGORIES: List[str] = [
    "rent",
    "utilities",
    "salaries",
    "marketing",
    "logistics",
]
NON_OPERATING_CATEGORIES: List[str] = [
    "interest",
    "taxes",
    "depreciation",
    "amortization",
]

# Canonical rent expenses that encode the ground-truth for the task
GROUND_TRUTH_RENT: Dict[int, float] = {
    2009: 14.1,
    2010: 21.3,
    2011: 26.7,
}

# We also create decoy years to make the dataset more cluttered.
DECOY_RENT_YEARS: Dict[int, float] = {
    2007: 8.5,
    2008: 10.7,
    2012: 28.0,
    2013: 30.2,
}


# ---------------------------------------------------------------------------
# Schema definition
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS expense_categories (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL,
            is_operating  INTEGER DEFAULT 1  -- 1=yes, 0=no (adds some noise)
        );

        CREATE TABLE IF NOT EXISTS yearly_expenses (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            year             INTEGER NOT NULL,
            category_id      INTEGER NOT NULL,
            amount_millions  REAL    NOT NULL,
            source           TEXT,
            FOREIGN KEY(category_id) REFERENCES expense_categories(id)
        );

        -- Quarterly split of the same data + jitter, purely for distraction.
        CREATE TABLE IF NOT EXISTS quarterly_expenses (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            year             INTEGER NOT NULL,
            quarter          INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            category_id      INTEGER NOT NULL,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY(category_id) REFERENCES expense_categories(id)
        );

        -- Additional table that looks relevant but is not required for the
        -- answer; serves to increase the search space.
        CREATE TABLE IF NOT EXISTS lease_payments_schedule (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            year              INTEGER NOT NULL,
            amount_thousands  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data generation / seeding helpers
# ---------------------------------------------------------------------------

def seed_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert expense categories and return a mapping name → id."""
    payload = []
    for name in OPERATING_CATEGORIES:
        payload.append((name, 1))  # operating = 1
    for name in NON_OPERATING_CATEGORIES:
        payload.append((name, 0))  # operating = 0

    conn.executemany(
        "INSERT OR IGNORE INTO expense_categories(name, is_operating) VALUES(?, ?);",
        payload,
    )
    conn.commit()

    cursor = conn.execute("SELECT id, name FROM expense_categories;")
    return {name: cid for cid, name in cursor.fetchall()}


def insert_yearly_expense(conn: sqlite3.Connection, year: int, category_id: int, amount: float):
    """Helper to insert one row into yearly_expenses."""
    conn.execute(
        """
        INSERT INTO yearly_expenses(year, category_id, amount_millions, source)
        VALUES(?, ?, ?, ?);
        """,
        (year, category_id, amount, "synthetic-generator"),
    )


def seed_yearly_expenses(conn: sqlite3.Connection, category_ids: Dict[str, int]):
    """Seed both ground-truth and decoy yearly numbers for all categories."""
    # 1. Insert RENT category with the canonical truth
    rent_id = category_ids["rent"]
    for y, amt in GROUND_TRUTH_RENT.items():
        insert_yearly_expense(conn, y, rent_id, amt)
    for y, amt in DECOY_RENT_YEARS.items():
        insert_yearly_expense(conn, y, rent_id, amt)

    # 2. Insert random numbers for every other category & year to act as noise
    rng = random.Random(42)
    years_to_cover = list(range(2007, 2014))
    for cat_name in (OPERATING_CATEGORIES + NON_OPERATING_CATEGORIES):
        if cat_name == "rent":
            continue  # already handled
        cid = category_ids[cat_name]
        for yr in years_to_cover:
            amount = round(rng.uniform(5.0, 120.0), 1)
            insert_yearly_expense(conn, yr, cid, amount)

    conn.commit()


def seed_quarterly_expenses(conn: sqlite3.Connection):
    """Populate quarterly_expenses by splitting yearly_expenses +/- jitter."""
    rng = random.Random(7)
    cursor = conn.execute(
        "SELECT year, category_id, amount_millions FROM yearly_expenses;"
    )
    rows = cursor.fetchall()
    for year, cat_id, annual_amount in rows:
        # Split into 4 quarters with small noise (ensures sum ≈ annual_amount)
        base_q = annual_amount / 4.0
        remaining = annual_amount
        for q in range(1, 5):
            if q < 4:
                jitter = rng.uniform(-0.1, 0.1)  # ±0.1 mln
                q_amt = round(base_q + jitter, 2)
                remaining -= q_amt
            else:
                q_amt = round(remaining, 2)  # force exact total
            conn.execute(
                """
                INSERT INTO quarterly_expenses(year, quarter, category_id, amount_millions)
                VALUES(?, ?, ?, ?);
                """,
                (year, q, cat_id, q_amt),
            )
    conn.commit()


def seed_lease_payment_schedule(conn: sqlite3.Connection):
    """Add irrelevant data that resembles the table in the 10-K disclosure."""
    data = [
        (2012, 22926),
        (2013, 23470),
        (2014, 26041),
        (2015, 24963),
        (2016, 18734),
        (2017, 69044),
    ]
    conn.executemany(
        "INSERT INTO lease_payments_schedule(year, amount_thousands) VALUES(?, ?);",
        data,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination filename for the SQLite DB.",
    )
    args = parser.parse_args()

    # Ensure destination directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(args.output) as conn:
        create_schema(conn)
        category_ids = seed_categories(conn)
        seed_yearly_expenses(conn, category_ids)
        seed_quarterly_expenses(conn)
        seed_lease_payment_schedule(conn)

    print(f"[augmented-db-generator] Database successfully written to {args.output}")


if __name__ == "__main__":
    main()
