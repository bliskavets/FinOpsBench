import argparse
import sqlite3

# Values extracted from the scenario text (in millions)
RENT_EXPENSE_DATA = [
    (2011, 76.0),
    (2012, 89.0),
    (2013, 94.0),
]

def create_db(db_path: str):
    """Create SQLite DB and populate it with the minimal data needed to answer the question."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists (helps when re-running the generator)
    cur.execute("DROP TABLE IF EXISTS rent_expense;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE rent_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO rent_expense (year, amount_million) VALUES (?, ?);",
        RENT_EXPENSE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
