import argparse
import sqlite3
import os

"""
This script generates a minimal synthetic SQLite database sufficient for
answering the question:
    "What is the unrealized gain (in millions) on the hedges of long-term debt for 2006?"

The unrealised gain is derived from the difference between the fair value and
carrying amount of the company’s long-term debt for the year 2006.

Database design (minimal version)
----------------------------------
Table: long_term_debt
    year             INTEGER  -- fiscal year
    carrying_amount  REAL     -- carrying amount of the debt (in millions USD)
    fair_value       REAL     -- fair value of the debt (in millions USD)

Only two rows are inserted (2005 & 2006).  Additional rows can be added later
in the augmented generator.
"""

def generate_db(db_path: str):
    # Remove existing db if present to allow re-generation
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE long_term_debt (
            year             INTEGER PRIMARY KEY,
            carrying_amount  REAL NOT NULL,
            fair_value       REAL NOT NULL
        );
        """
    )

    # Insert the minimal data needed
    debts = [
        (2005, 1482.9, 1496.6),
        (2006, 2311.6, 2314.1),
    ]
    cur.executemany(
        "INSERT INTO long_term_debt (year, carrying_amount, fair_value) VALUES (?,?,?);",
        debts,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()
