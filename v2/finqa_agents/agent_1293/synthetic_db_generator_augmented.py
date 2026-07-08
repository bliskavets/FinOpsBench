import argparse
import sqlite3
import os
from datetime import datetime

"""Synthetic DB generator (augmented version)

We increase the complexity of the original structure by introducing two related tables:

1. categories  – a dimension table that stores a unique id and name for every
   intangible-asset category.

2. lifecycle_statistics – a fact table that stores the weighted-average useful
   life for a given category and fiscal year.  Each category can therefore have
   several historical records.  The *latest* (largest fiscal year) record is the
   one that matters for the current question, but an agent has to understand
   the existence of multiple records and pick the most recent one.

Additional, completely irrelevant rows are inserted to add noise so that an
agent cannot simply take the first row that matches the category name.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

CATEGORIES = [
    # (name, list_of_(year, weighted_avg_useful_life))
    ("purchased technology", [(2011, 5.5), (2013, 6)]),
    ("customer contracts and relationships", [(2011, 9.5), (2013, 10)]),
    ("trademarks", [(2010, 7.0), (2011, 7.5), (2013, 8)]),
    ("acquired rights to use technology", [(2011, 7.8), (2013, 8)]),
    ("localization", [(2013, 1)]),
    ("other intangibles", [(2012, 3.2), (2013, 3)]),
    # Noise / decoy categories that are not relevant for the question
    ("goodwill", [(2013, 0)]),
    ("internally developed software", [(2012, 4), (2013, 4.1)]),
]


def build_db(db_path: str = DB_DEFAULT_PATH):
    # Always start from scratch so repeated invocations give the same result
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for safety (though not strictly necessary here)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lifecycle_statistics (
            id                              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id                     INTEGER NOT NULL,
            fiscal_year                     INTEGER NOT NULL,
            weighted_average_useful_life    REAL    NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )

    # Populate tables
    for name, records in CATEGORIES:
        # Insert into categories, fetch id
        cur.execute("INSERT INTO categories (name) VALUES (?);", (name,))
        cat_id = cur.lastrowid
        # Insert lifecycle rows
        for year, life in records:
            cur.execute(
                """
                INSERT INTO lifecycle_statistics (category_id, fiscal_year, weighted_average_useful_life)
                VALUES (?, ?, ?);
                """,
                (cat_id, year, life),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with multiple tables and historical records.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()