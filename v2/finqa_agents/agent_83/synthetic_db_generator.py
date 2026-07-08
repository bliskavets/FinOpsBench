import sqlite3
import argparse
import os

"""
This script generates a minimal sqlite database that contains the values
needed to answer the question:
    "what percentage of total reorganization items net consisted of labor-deemed claims in 2013?"

Schema (minimal version):
--------------------------------------------------
reorg_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name       TEXT NOT NULL,
    year            INTEGER NOT NULL,
    amount_millions REAL    NOT NULL
)

The table is populated with the figures that appear in the scenario for the
year 2013.  All monetary amounts are stored in millions of U.S. dollars – the
same unit used inside the narrative.

The future, more elaborate, augmented generator will break this information
into several related tables and add distracting/irrelevant rows, but for the
initial environment we keep the layout minimal and sufficient.
"""

DATA_2013 = [
    ("labor-related deemed claim",                                    2013, 1733.0),
    ("aircraft and facility financing renegotiations and rejections", 2013,  325.0),
    ("fair value of conversion discount",                             2013,  218.0),
    ("professional fees",                                             2013,  199.0),
    ("other",                                                         2013,  180.0),
    ("total reorganization items net",                                2013, 2655.0),
]

def create_db(path: str):
    # Ensure the folder exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists (makes script idempotent)
    cur.execute("DROP TABLE IF EXISTS reorg_items")

    cur.execute(
        """
        CREATE TABLE reorg_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO reorg_items (item_name, year, amount_millions) VALUES (?, ?, ?)",
        DATA_2013,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
