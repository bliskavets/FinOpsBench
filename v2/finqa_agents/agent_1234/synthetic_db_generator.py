import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
Creates a minimal SQLite database that contains the information required to
answer the question:
    "What was the change in unrecognized tax benefits between 2007 and 2008?"

Schema (v1):
    Table: unrecognized_tax_benefits
        year                INTEGER PRIMARY KEY
        balance_millions    INTEGER          -- absolute value, in millions USD

Only the data strictly required for the computation is inserted.  Further
complexity will be introduced in the augmented version of this generator.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Re-create the table from scratch to make the script idempotent.
    cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefits")

    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            balance_millions INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the three years of balances taken from the scenario table."""
    data = [
        (2007, 794),  # balance at 31-Dec-2007, in millions USD (absolute value)
        (2008, 435),  # balance at 31-Dec-2008
        (2009, 308),  # balance at 31-Dec-2009  (not needed for the answer but included)
    ]
    conn.executemany(
        "INSERT INTO unrecognized_tax_benefits (year, balance_millions) VALUES (?, ?)",
        data,
    )
    conn.commit()


def generate_database(path: str):
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
