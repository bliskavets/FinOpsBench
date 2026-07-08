import argparse
import sqlite3
import os

"""
This script generates a **minimal** SQLite database that is sufficient to answer the
question: "What was the growth rate of the loans held-for-sale that are carried at
LOCOM from 2009 to 2010?"

Database design (minimal version):

Table: loans_held_for_sale
----------------------------------------------------------
| year TEXT PRIMARY KEY  |  aggregate_cost REAL  |
| fair_value REAL        |  level2 REAL          |
| level3 REAL            |                       |
----------------------------------------------------------

Only two rows are inserted (2009 and 2010) with the data extracted from the
scenario.  All monetary amounts are stored **in billions of dollars** exactly as
presented in the original table so that no scaling is required later.
"""


def create_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Connect (will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # (Re)create table
    cur.execute("DROP TABLE IF EXISTS loans_held_for_sale;")
    cur.execute(
        """
        CREATE TABLE loans_held_for_sale (
            year TEXT PRIMARY KEY,
            aggregate_cost REAL,
            fair_value REAL,
            level2 REAL,
            level3 REAL
        );
        """
    )

    # Insert the two rows needed for answering the question
    rows = [
        ("2009", 2.5, 1.6, 0.3, 1.3),  # December 31, 2009 figures (in billions)
        ("2010", 3.1, 2.5, 0.7, 1.8),  # December 31, 2010 figures (in billions)
    ]
    cur.executemany(
        "INSERT INTO loans_held_for_sale(year, aggregate_cost, fair_value, level2, level3) VALUES (?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the financial scenario.")
    parser.add_argument(
        "--output",
        type=str,
        required=True,
        help="Path where the SQLite database will be created (e.g., ./synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
