import argparse
import random
import sqlite3
from pathlib import Path

###############################################################################
#  Augmented synthetic database generator                                     #
#  ------------------------------------------------------------------------- #
#  The original (minimal) database contained a single table with the numbers  #
#  that matter for the question.  In this *augmented* version we introduce a  #
#  richer schema so that retrieving the same information requires more hops.  #
#                                                                             #
#  Tables                                                                     #
#  ------                                                                     #
#  1. years                 – canonical list of fiscal years                 #
#  2. categories            – all expenditure categories with metadata       #
#  3. expenditures          – fact table linking a year to a category amount #
#                                                                             #
#  Additional (irrelevant/distractor) rows are inserted to make the task      #
#  harder for an agent that plans poorly.                                     #
###############################################################################

RECURRING_CATEGORIES = [
    "recurring tenant improvements",
    "recurring leasing costs",
    "building improvements",
]

NON_RECURRING_CATEGORIES = [
    "land acquisitions",
    "property dispositions",
    "corporate overhead",
    "debt repayment fees",
]

# Amounts that matter for the answer – identical to the source document
CORE_AMOUNTS = {
    2007: {
        "recurring tenant improvements": 45296.0,
        "recurring leasing costs": 32238.0,
        "building improvements": 8402.0,
    },
    2006: {
        "recurring tenant improvements": 41895.0,
        "recurring leasing costs": 32983.0,
        "building improvements": 8122.0,
    },
    2005: {
        "recurring tenant improvements": 60633.0,
        "recurring leasing costs": 33175.0,
        "building improvements": 15232.0,
    },
}

# Helper to generate random but reasonable dollar amounts for distractor rows

def _random_amount(low=1000, high=90000):
    return round(random.uniform(low, high), 2)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            is_recurring INTEGER NOT NULL,          -- 1 = True, 0 = False
            reporting_group TEXT                    -- optional grouping label
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenditures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year_id)    REFERENCES years(id),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years 2004-2009 (some are irrelevant)
    for yr in range(2004, 2010):
        cur.execute("INSERT OR IGNORE INTO years (fiscal_year) VALUES (?);", (yr,))

    # Insert categories
    for cat in RECURRING_CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO categories (name, is_recurring, reporting_group) VALUES (?,?,?);",
            (cat, 1, "recurring"),
        )

    for cat in NON_RECURRING_CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO categories (name, is_recurring, reporting_group) VALUES (?,?,?);",
            (cat, 0, "non-recurring"),
        )

    conn.commit()


def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM years WHERE fiscal_year = ?;", (year,))
    return cur.fetchone()[0]


def _get_category_id(conn: sqlite3.Connection, cat_name: str) -> int:
    cur = conn.execute("SELECT id FROM categories WHERE name = ?;", (cat_name,))
    return cur.fetchone()[0]


def populate_expenditures(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert core (truthful) numbers first
    for year, categories in CORE_AMOUNTS.items():
        yr_id = _get_year_id(conn, year)
        for cat, amt in categories.items():
            cat_id = _get_category_id(conn, cat)
            cur.execute(
                "INSERT INTO expenditures (year_id, category_id, amount) VALUES (?,?,?);",
                (yr_id, cat_id, amt),
            )

    # Insert distractor amounts for every other (and same) year
    for year in range(2004, 2010):
        yr_id = _get_year_id(conn, year)
        for cat in NON_RECURRING_CATEGORIES:
            cat_id = _get_category_id(conn, cat)
            # create a *lot* of noise rows (some duplicate categories / years)
            for _ in range(random.randint(1, 3)):
                cur.execute(
                    "INSERT INTO expenditures (year_id, category_id, amount) VALUES (?,?,?);",
                    (yr_id, cat_id, _random_amount()),
                )

    conn.commit()


def main(db_path: str):
    # ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_expenditures(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    random.seed(42)  # deterministic noise for reproducibility
    main(args.output)

    print(f"Augmented synthetic database created at {args.output}")