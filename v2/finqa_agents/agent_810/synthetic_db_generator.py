import argparse
import sqlite3
import os

# --------------------------------------------------------------------------------------
# synthetic_db_generator.py
# --------------------------------------------------------------------------------------
# This script creates a tiny SQLite database that contains exactly the information
# necessary to answer the question:
# "what is the total amount amortized to revenue in the last three years, (in millions)?"
# --------------------------------------------------------------------------------------
# The schema is deliberately minimal at this stage:
#     amortized_revenue(year INTEGER PRIMARY KEY, amount_millions INTEGER)
#
# Rows inserted (amounts in millions):
#     2007  -> 50
#     2008  -> 76
#     2009  -> 53
#
# An agent (later, via tools) will have to fetch each of these values and sum them.
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortized_revenue (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Core data needed to answer the question
    amortized_rows = [
        (2007, 50),
        (2008, 76),
        (2009, 53),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO amortized_revenue(year, amount_millions) VALUES (?, ?);",
        amortized_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
