import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains just enough
information to answer the question:

    "What would the 2010 balance be in billions for securities purchased under
     resale agreements if the fair value resale agreements were excluded?"

Schema (minimal version)
-----------------------
1. financing_balances
      id          INTEGER PRIMARY KEY AUTOINCREMENT
      year        INTEGER                  -- e.g. 2010
      category    TEXT                     -- e.g. "securities purchased under resale agreements"
      amount_million REAL                  -- balance in *millions* of USD

2. fair_value_components
      id          INTEGER PRIMARY KEY AUTOINCREMENT
      year        INTEGER
      category    TEXT
      amount_billion REAL                 -- portion accounted for at fair value (in *billions*)

The two-table design already prepares the ground for a multi-hop reasoning path
(total minus fair-value component) while keeping the initial environment
straight-forward.
"""

def build_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Clean start – drop tables if they already exist
        cur.execute("DROP TABLE IF EXISTS financing_balances;")
        cur.execute("DROP TABLE IF EXISTS fair_value_components;")

        # Create tables
        cur.execute(
            """
            CREATE TABLE financing_balances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount_million REAL NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE fair_value_components (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount_billion REAL NOT NULL
            );
            """
        )

        # Populate financing balances (figures from the scenario table; units: millions)
        financing_rows = [
            (2010, "securities purchased under resale agreements", 222_302),
            (2009, "securities purchased under resale agreements", 195_328),
            # Extra (irrelevant for the main question but realistic)
            (2010, "securities borrowed", 123_587),
            (2009, "securities borrowed", 119_630),
        ]
        cur.executemany(
            "INSERT INTO financing_balances (year, category, amount_million) VALUES (?, ?, ?);",
            financing_rows,
        )

        # Populate fair-value components (units: billions)
        fv_rows = [
            (2010, "securities purchased under resale agreements", 20.3),
            (2009, "securities purchased under resale agreements", 20.5),
            # Extra example rows for completeness
            (2010, "securities borrowed", 14.0),
            (2009, "securities borrowed", 7.0),
        ]
        cur.executemany(
            "INSERT INTO fair_value_components (year, category, amount_billion) VALUES (?, ?, ?);",
            fv_rows,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()