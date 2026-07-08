import argparse
import sqlite3
import os

"""
Synthetic Database Generator
---------------------------
Creates a small SQLite database that contains the minimum information
necessary to answer the question:

    "What is the amount of the decrease observed in the total net of cash
    collateral during 2017 and 2018, in millions of dollars?"

The database consists of a single table – `derivative_receivables` – which
stores (metric, year, amount) tuples.  Only two rows (for 2017 and 2018) are
required for the core task, but having them in a structured form will allow
higher-level tools to query the data rather than hard-coding the values.
"""

def generate_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so we always get a clean build
    cur.execute("DROP TABLE IF EXISTS derivative_receivables;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE derivative_receivables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_mn INTEGER NOT NULL  -- stored in millions of dollars
        );
        """
    )

    # Insert the rows necessary for our task
    data = [
        ("total net of cash collateral", 2018, 54213),
        ("total net of cash collateral", 2017, 56523),
    ]

    cur.executemany(
        "INSERT INTO derivative_receivables (metric, year, amount_mn) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
