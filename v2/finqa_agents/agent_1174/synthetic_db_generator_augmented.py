import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator for the financial scenario.

Compared with the initial generator, this version introduces a more
realistic (and therefore more complex) schema made of several tables and
multiple categories of liabilities / expenses.              

Tables
------
1. liability_category
   - category_id   INTEGER PRIMARY KEY AUTOINCREMENT
   - name          TEXT UNIQUE NOT NULL                -- e.g. "Deferred Compensation and Benefit Liability"

2. liability_amount
   - id            INTEGER PRIMARY KEY AUTOINCREMENT
   - category_id   INTEGER NOT NULL                    -- FK → liability_category
   - year          INTEGER NOT NULL
   - amount        REAL    NOT NULL                   -- stored in millions
   - FOREIGN KEY (category_id) REFERENCES liability_category(category_id)

3. expense_amount  (purely distractor data for the agent)
   - id            INTEGER PRIMARY KEY AUTOINCREMENT
   - category_id   INTEGER NOT NULL                    -- FK → liability_category
   - year          INTEGER NOT NULL
   - amount        REAL    NOT NULL                   -- stored in millions
   - FOREIGN KEY (category_id) REFERENCES liability_category(category_id)

The sought-after figures (2017 & 2018 liability amounts for the
"Deferred Compensation and Benefit Liability" category) are present among
many decoy rows so that the retrieval path is no longer trivial.
"""

###############################################################################
# Helper functions                                                             #
###############################################################################

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection (and file, if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the augmented schema."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS liability_category (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS liability_amount (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES liability_category(category_id)
        );

        CREATE TABLE IF NOT EXISTS expense_amount (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES liability_category(category_id)
        );
        """
    )
    conn.commit()


def seed_categories(conn: sqlite3.Connection) -> dict:
    """Insert categories and return a mapping name -> id."""
    categories = [
        "Deferred Compensation and Benefit Liability",  # the relevant one
        "Accrued Payroll",
        "Other Postretirement Benefits",
        "Long-Term Debt",
        "Environmental Reserves",
    ]

    conn.executemany(
        "INSERT OR IGNORE INTO liability_category (name) VALUES (?);",
        [(c,) for c in categories],
    )
    conn.commit()

    cur = conn.execute("SELECT category_id, name FROM liability_category;")
    mapping = {name: cid for cid, name in cur.fetchall()}
    return mapping


def seed_liability_amounts(conn: sqlite3.Connection, cat_map: dict):
    """Insert the liability amounts for all categories (decoys included)."""
    rows = []

    # Target category with true numbers (years 2015-2019)
    true_liability_data = {
        2015: 205.7,
        2016: 218.9,
        2017: 213.2,  # ← needed
        2018: 196.2,  # ← needed
        2019: 190.4,
    }
    for year, amt in true_liability_data.items():
        rows.append((cat_map["Deferred Compensation and Benefit Liability"], year, amt))

    # Decoy categories with random plausible data (2014-2020)
    random.seed(42)
    for cat_name in cat_map:
        if cat_name == "Deferred Compensation and Benefit Liability":
            continue
        for yr in range(2014, 2021):
            rows.append((cat_map[cat_name], yr, round(random.uniform(50, 500), 1)))

    conn.executemany(
        """
        INSERT INTO liability_amount (category_id, year, amount)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def seed_expense_amounts(conn: sqlite3.Connection, cat_map: dict):
    """Insert distractor expense data, including the textual values that may mislead an agent."""
    rows = []

    # Expenses for the target category (include the figures mentioned in the scenario but *not* needed)
    expense_data_true_cat = {
        2016: 18.5,
        2017: 18.5,
        2018: 10.0,
    }
    for year, amt in expense_data_true_cat.items():
        rows.append((cat_map["Deferred Compensation and Benefit Liability"], year, amt))

    # Random expenses for other categories
    random.seed(123)
    for cat_name in cat_map:
        if cat_name == "Deferred Compensation and Benefit Liability":
            continue
        for yr in range(2014, 2021):
            rows.append((cat_map[cat_name], yr, round(random.uniform(5, 50), 1)))

    conn.executemany(
        """
        INSERT INTO expense_amount (category_id, year, amount)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def build_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start from scratch for idempotency

    with create_connection(db_path) as conn:
        create_tables(conn)
        cat_map = seed_categories(conn)
        seed_liability_amounts(conn, cat_map)
        seed_expense_amounts(conn, cat_map)

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the augmented SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    build_db(args.output)

    print(f"Augmented synthetic database created at: {args.output.resolve()}")


if __name__ == "__main__":
    main()
