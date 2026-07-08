import argparse
import random
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic (augmented) database generator
# --------------------------------------------------------------------------------------
# The goal of this augmented generator is to create a richer schema than the minimal
# one that still contains the information needed to answer the question:
#     "What was the average rent expense from 2011 to 2013 in millions?"
#
# We do so by:                                                             
#   1. Introducing a dimension table `expense_category` and a fact table `lease_expense`.
#   2. Populating multiple categories (Rent, Utilities, Maintenance, Security, Cleaning)
#      across several years so that only a subset of rows are relevant.   
#   3. Adding realistic-looking but irrelevant records (different categories / years)
#      to make the reasoning path longer for an agent.
# --------------------------------------------------------------------------------------

# Ground-truth rent expenses (in millions) that appear in the scenario text
GROUND_TRUTH_RENT = {
    2011: 76.0,
    2012: 89.0,
    2013: 94.0,
}

# To increase difficulty, we will generate additional years (2010-2016) and extra
# categories with random amounts.
YEARS = list(range(2010, 2017))  # 2010 … 2016 inclusive
CATEGORIES = [
    "Rent",        # the relevant one
    "Utilities",
    "Maintenance",
    "Security",
    "Cleaning",
]


def create_schema(cur: sqlite3.Cursor):
    """Create the tables required for the augmented environment."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS lease_expense;
        DROP TABLE IF EXISTS expense_category;

        CREATE TABLE expense_category (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE lease_expense (
            expense_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            description   TEXT,
            FOREIGN KEY (category_id) REFERENCES expense_category(category_id)
        );
        """
    )


def seed_categories(cur: sqlite3.Cursor) -> dict:
    """Insert categories and return mapping from name -> category_id."""
    mapping = {}
    for cat in CATEGORIES:
        cur.execute("INSERT INTO expense_category (name) VALUES (?);", (cat,))
        mapping[cat] = cur.lastrowid
    return mapping


def random_amount(low=10, high=150):
    """Generate a random float with one decimal place between low and high."""
    value = random.uniform(low, high)
    return round(value, 1)


def seed_lease_expenses(cur: sqlite3.Cursor, cat_map: dict):
    """Populate the lease_expense table with both relevant and distractor data."""
    # Insert ground-truth rent amounts for 2011-2013 exactly as per scenario.
    for year, amount in GROUND_TRUTH_RENT.items():
        cur.execute(
            """
            INSERT INTO lease_expense (year, category_id, amount_million, description)
            VALUES (?, ?, ?, ?);
            """,
            (year, cat_map["Rent"], amount, "Premises rent – actual from SEC filing"),
        )

    # Insert additional rent amounts for other years (may mislead)
    for year in YEARS:
        if year in GROUND_TRUTH_RENT:
            continue  # already inserted
        fake_rent = random_amount(60, 120)
        cur.execute(
            "INSERT INTO lease_expense (year, category_id, amount_million, description) VALUES (?, ?, ?, ?);",
            (year, cat_map["Rent"], fake_rent, "Synthetic rent expense"),
        )

    # Insert non-rent categories for ALL years
    for cat in CATEGORIES:
        if cat == "Rent":
            continue
        for year in YEARS:
            cur.execute(
                "INSERT INTO lease_expense (year, category_id, amount_million, description) VALUES (?, ?, ?, ?);",
                (year, cat_map[cat], random_amount(), f"Synthetic {cat.lower()} expense"),
            )


def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-keys
    cur.execute("PRAGMA foreign_keys = ON;")

    create_schema(cur)
    cat_map = seed_categories(cur)
    seed_lease_expenses(cur, cat_map)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()

    # Ensure output directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    create_db(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
