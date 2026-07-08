import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create the synthetic_finance.db SQLite database with the minimal schema
    required to answer the question.  The database will contain a single table
    `percentage_rentals` holding the percentage-rent amounts (in thousands of
    dollars) for each fiscal year mentioned in the scenario.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS percentage_rentals;")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE percentage_rentals (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER  -- stored in thousands of dollars
        );
        """
    )

    # Insert the data extracted from the scenario.
    data = [
        (2011, 8482),  # $8,482,000  => 8,482 (thousands)
        (2010, 7912),  # $7,912,000
        (2009, 8394),  # $8,394,000  (included for completeness, not needed)
    ]
    cur.executemany(
        "INSERT INTO percentage_rentals(year, amount_thousands) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the finance scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
