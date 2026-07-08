import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator (Step 5)
----------------------------------------
This script creates a *richer* SQLite database than the minimal version built
in step 2.  The objective of this augmented schema is to make the retrieval
path for the correct answer less obvious and to introduce distractor data that
may mis-lead a naïve agent.

Schema overview (only the pieces relevant to the later tool set are
listed; extra tables/rows are added as decoys):

1.  expense_categories
        id INTEGER  PRIMARY KEY
        name TEXT    -- e.g. "incremental_severance", "total_severance", …

2.  severance_expenses
        year INTEGER
        category_id INTEGER  -- FK → expense_categories.id
        amount REAL          -- stored in *thousands* of dollars
        PRIMARY KEY (year, category_id)

3.  misc_expenses        -- purely a distractor
        year INTEGER
        expense_type TEXT
        amount REAL

4.  benefit_payments     -- unrelated data from the original scenario
        year INTEGER PRIMARY KEY
        benefit_payments REAL
        expected_subsidy  REAL
        net_benefit REAL

The *true* numbers required for answering the question are embedded inside
`severance_expenses` rows with the appropriate `category_id`.
"""

# --------------------------------------------------------------------------- #
#  CONSTANTS                                                                  #
# --------------------------------------------------------------------------- #

# Canonical values taken from the original disclosure (amounts already in
# thousands of USD)
TRUTHFUL_SEVERANCE_DATA = {
    2007: {"incremental_severance": -3418.0, "total_severance": 21284.0},
    2008: {"incremental_severance":  2643.0, "total_severance": 32997.0},
    2009: {"incremental_severance":  3471.0, "total_severance": 135113.0},
}

# Expense categories that are irrelevant to the final answer (decoys)
ADDITIONAL_CATEGORIES = [
    "administrative_severance",  # sounds relevant but is not used
    "marketing_expense",
    "it_investment",
]

# Benefit-payments table rows (copied from scenario).  Amounts converted to
# float for convenience.
BENEFIT_PAYMENTS_ROWS = [
    (2010, 2714.0, 71.0, 2643.0),
    (2011, 3028.0, 91.0, 2937.0),
    (2012, 3369.0, 111.0, 3258.0),
    (2013, 3660.0, 134.0, 3526.0),
    (2014, 4019.0, 151.0, 3868.0),
    # rolled-up period 2015-2019 (kept as 2015 for simplicity)
    (2015, 22686.0, 1071.0, 21615.0),
]


# --------------------------------------------------------------------------- #
#  DB BUILD HELPERS                                                           #
# --------------------------------------------------------------------------- #

def _prepare_connection(db_path: str) -> sqlite3.Connection:
    """Create a new SQLite connection, ensuring the parent folder exists."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE expense_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE severance_expenses (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,   -- stored in thousands USD
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        )
        """
    )

    # distractor table: misc_expenses
    cur.execute(
        """
        CREATE TABLE misc_expenses (
            year INTEGER,
            expense_type TEXT,
            amount REAL
        )
        """
    )

    # benefit payments table (completely irrelevant to the target answer)
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            year INTEGER PRIMARY KEY,
            benefit_payments REAL,
            expected_subsidy REAL,
            net_benefit REAL
        )
        """
    )

    conn.commit()


def _insert_expense_categories(conn: sqlite3.Connection) -> dict[str, int]:
    """Insert categories and return a mapping category_name → id."""
    cur = conn.cursor()

    all_categories = list({
        "incremental_severance",
        "total_severance",
        *ADDITIONAL_CATEGORIES,
    })

    cur.executemany(
        "INSERT INTO expense_categories (name) VALUES (?)", [(c,) for c in all_categories]
    )
    conn.commit()

    # Fetch back the ids for quick reference
    cur.execute("SELECT id, name FROM expense_categories")
    return {name: cid for cid, name in cur.fetchall()}


def _insert_severance_data(conn: sqlite3.Connection, cat_ids: dict[str, int]) -> None:
    cur = conn.cursor()

    rows_to_insert = []

    # Insert truthful incremental & total severance rows
    for yr, data in TRUTHFUL_SEVERANCE_DATA.items():
        rows_to_insert.append((yr, cat_ids["incremental_severance"], data["incremental_severance"]))
        rows_to_insert.append((yr, cat_ids["total_severance"], data["total_severance"]))

    # Add several decoy rows for each additional category and a wider year range
    for yr in range(2005, 2013):
        for decoy_cat in ADDITIONAL_CATEGORIES:
            # Generate a random amount between 1k and 200k (thousand USD) – irrelevant noise
            noise_amount = round(random.uniform(1000, 200000), 2)
            rows_to_insert.append((yr, cat_ids[decoy_cat], noise_amount))

    cur.executemany(
        """
        INSERT INTO severance_expenses (year, category_id, amount)
        VALUES (?, ?, ?)
        """,
        rows_to_insert,
    )

    conn.commit()


def _insert_misc_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert benefit payments (distractor but true to the scenario)
    cur.executemany(
        "INSERT INTO benefit_payments VALUES (?,?,?,?)",
        BENEFIT_PAYMENTS_ROWS,
    )

    # Populate misc_expenses with random noise
    misc_rows = []
    for yr in range(2005, 2015):
        for etype in ("research", "travel", "advertising"):
            misc_rows.append((yr, etype, round(random.uniform(500, 5000), 2)))
    cur.executemany("INSERT INTO misc_expenses VALUES (?,?,?)", misc_rows)

    conn.commit()


# --------------------------------------------------------------------------- #
#  PUBLIC ENTRYPOINT                                                          #
# --------------------------------------------------------------------------- #

def build_database(db_path: str = "synthetic_finance.db") -> None:
    """Top-level helper that orchestrates DB creation and population."""
    conn = _prepare_connection(db_path)
    try:
        _create_schema(conn)
        cat_ids = _insert_expense_categories(conn)
        _insert_severance_data(conn, cat_ids)
        _insert_misc_tables(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator (finance scenario)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
