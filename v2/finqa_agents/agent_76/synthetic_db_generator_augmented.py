import argparse
import sqlite3
from pathlib import Path
import random


def create_db(db_path: Path):
    """Create an augmented SQLite database that stores capital expenditure
    information at a more granular (per-category) level.

    The schema intentionally separates categories and yearly expenditure
    amounts to make the retrieval path longer.  Only a subset of the data
    (the *recurring* categories) is relevant for the question, while extra
    non-recurring categories and additional years are inserted as noise to
    increase the environment’s complexity.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Make the script idempotent
    cur.execute("DROP TABLE IF EXISTS expenditures")
    cur.execute("DROP TABLE IF EXISTS categories")

    # Master list of expenditure categories
    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            is_recurring INTEGER NOT NULL CHECK (is_recurring IN (0, 1))
        )
        """
    )

    # Year-by-year spend, linked to a category
    cur.execute(
        """
        CREATE TABLE expenditures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount INTEGER NOT NULL,   -- stored in thousands of dollars
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
        """
    )

    # Insert categories – three are recurring (relevant) and three are not
    categories = [
        ("recurring tenant improvements", 1),
        ("recurring leasing costs", 1),
        ("building improvements", 1),
        ("land acquisitions", 0),
        ("debt repayment", 0),
        ("one-time restructuring costs", 0),
    ]
    cur.executemany("INSERT INTO categories (name, is_recurring) VALUES (?, ?)", categories)

    # Map from category name to its generated primary-key id
    cur.execute("SELECT id, name FROM categories")
    cat_id = {name: cid for cid, name in cur.fetchall()}

    # Ground-truth numbers for *recurring* categories (taken from the scenario)
    recurring_amounts = {
        "recurring tenant improvements": {2006: 41895, 2007: 45296, 2008: 36885},
        "recurring leasing costs":      {2006: 32983, 2007: 32238, 2008: 28205},
        "building improvements":        {2006:  8122, 2007:  8402, 2008:  9724},
    }

    expenditure_rows: list[tuple[int, int, int]] = []
    for cat, yearly in recurring_amounts.items():
        cid = cat_id[cat]
        for yr, amt in yearly.items():
            expenditure_rows.append((cid, yr, amt))

    # Add "noise" – random amounts for non-recurring categories across 2005-2009
    random.seed(42)
    noise_years = [2005, 2006, 2007, 2008, 2009]
    for cat in ["land acquisitions", "debt repayment", "one-time restructuring costs"]:
        cid = cat_id[cat]
        for yr in noise_years:
            expenditure_rows.append((cid, yr, random.randint(10_000, 70_000)))

    cur.executemany(
        "INSERT INTO expenditures (category_id, year, amount) VALUES (?, ?, ?)",
        expenditure_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
