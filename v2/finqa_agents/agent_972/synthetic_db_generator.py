import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (initial version)
# -----------------------------------------------------------------------------
# This script produces the minimal database schema and data needed to answer the
# question: "what was the percentage change in rental expense between 2003 and
# 2004?".
#
# Schema
# ------
# Table: rental_expenses
#   year INTEGER PRIMARY KEY
#   expense INTEGER  -- rental expense net of sub-lease income (in thousands USD)
# -----------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Drop the table if it already exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS rental_expenses;")

    # 2. Create the table
    cur.execute(
        """
        CREATE TABLE rental_expenses (
            year INTEGER PRIMARY KEY,
            expense INTEGER
        );
        """
    )

    # 3. Populate the table with the values extracted from the scenario
    #    Values are expressed exactly as they appear in the scenario (in
    #    thousands of dollars).
    rows = [
        (2002, 2462),
        (2003, 4963),
        (2004, 4660),
    ]
    cur.executemany("INSERT INTO rental_expenses (year, expense) VALUES (?, ?);", rows)

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite file to create")
    args = parser.parse_args()

    # Create/connect & build DB
    conn = sqlite3.connect(args.output)
    build_db(conn)
    conn.close()


if __name__ == "__main__":
    main()
