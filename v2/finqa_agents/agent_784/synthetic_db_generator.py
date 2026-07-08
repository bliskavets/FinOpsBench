import argparse
import sqlite3


def create_db(db_path: str):
    """Create a SQLite DB containing the minimal schema and data needed for the question.

    Schema:
        interest_income(
            year INTEGER PRIMARY KEY,
            amount_million INTEGER  -- interest income in millions of USD
        )
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-creation
    cur.execute("DROP TABLE IF EXISTS interest_income")

    # Create the table
    cur.execute(
        """
        CREATE TABLE interest_income (
            year INTEGER PRIMARY KEY,
            amount_million INTEGER NOT NULL
        )
        """
    )

    # Insert the three years of data
    rows = [
        (2010, 311),
        (2009, 407),
        (2008, 653),
    ]
    cur.executemany(
        "INSERT INTO interest_income (year, amount_million) VALUES (?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
