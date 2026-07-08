import argparse
import sqlite3

"""
This script generates a very small synthetic sqlite database that is *just enough*
for answering the sample question:
    "What was the greatest annual amount in millions of cumulative foreign currency translation?"

The database contains a single table that stores the cumulative foreign currency
translation amount (in millions) for several fiscal years.

Table: cumulative_foreign_currency_translation
------------------------------------------------
| year INTEGER PRIMARY KEY | amount_millions INTEGER |
------------------------------------------------

Rows (derived from the scenario’s data table):
    1. year = 2008, amount_millions = 59
    2. year = 2007, amount_millions = 70
    3. year = 2006, amount_millions = 19

The script creates the database file specified via --output (default
"synthetic_finance.db"). It will overwrite the file if it already exists.
"""

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to ensure idempotence
    cur.execute("DROP TABLE IF EXISTS cumulative_foreign_currency_translation;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE cumulative_foreign_currency_translation (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER NOT NULL
        );
        """
    )

    # Insert the synthetic rows
    data = [
        (2008, 59),
        (2007, 70),
        (2006, 19),
    ]
    cur.executemany(
        "INSERT INTO cumulative_foreign_currency_translation (year, amount_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()