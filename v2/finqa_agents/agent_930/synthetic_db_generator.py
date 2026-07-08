import sqlite3
import argparse
import os


def create_database(output_path: str):
    """Create a synthetic SQLite database that contains only the data
    necessary to answer the question:
        "What was the average capital expenditures from 2011 to 2013 in millions?"

    The DB will have a single table:
        capital_expenditures(year INTEGER PRIMARY KEY, amount_million REAL)
    """

    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        cur = conn.cursor()
        # Create table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS capital_expenditures (
                year INTEGER PRIMARY KEY,
                amount_million REAL NOT NULL
            );
            """
        )

        # Remove any existing rows for idempotency
        cur.execute("DELETE FROM capital_expenditures;")

        # Insert the required rows
        rows = [
            (2011, 61.2),
            (2012, 79.4),
            (2013, 70.6),
        ]
        cur.executemany(
            "INSERT INTO capital_expenditures(year, amount_million) VALUES (?, ?);",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the capital expenditures scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
