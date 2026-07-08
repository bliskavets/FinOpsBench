import argparse
import sqlite3
import os

"""
This script generates a minimal SQLite database that contains the
information needed to compute the answer to the question:
    "What was the percent of the labor-related deemed claim to the total
     re-organization costs?"

The schema purposefully tries to mimic how a real financial reporting
system might store numbers.  We keep the initial version very small – it
only includes what is strictly necessary for the computation (the
augmented version created in the following step will enlarge it).

Schema
------
reorganization_items
    id                INTEGER PRIMARY KEY
    fiscal_year       INTEGER  -- e.g. 2013
    item_name         TEXT     -- e.g. "labor_related_deemed_claim"
    amount_millions   REAL     -- numbers expressed in millions USD
"""

def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop the table if it already exists so re-running the script starts fresh.
    cur.execute("DROP TABLE IF EXISTS reorganization_items;")
    cur.execute(
        """
        CREATE TABLE reorganization_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required to compute the answer."""
    rows = [
        # 2013 figures (amounts in millions USD)
        (2013, "labor_related_deemed_claim", 1733),
        (2013, "aircraft_and_facility_financing", 325),
        (2013, "fair_value_of_conversion_discount", 218),
        (2013, "professional_fees", 199),
        (2013, "other", 180),
        (2013, "total_reorganization_items", 2655),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO reorganization_items (fiscal_year, item_name, amount_millions) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create / connect and build schema + seed data
    conn = sqlite3.connect(args.output)
    try:
        init_db(conn)
        seed_data(conn)
        print(f"Synthetic database generated at: {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
