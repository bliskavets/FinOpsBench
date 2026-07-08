import argparse
import sqlite3
import os

def generate_db(db_path: str):
    """Generate a minimal SQLite database containing the information
    necessary to answer the question about recognised charges for 2005
    and 2004 due to modification of stock-option vesting/exercise terms.

    Schema:
        charges_modifications (
            year INTEGER PRIMARY KEY,
            amount_million REAL,  -- amount of recognised charges in millions
            note TEXT             -- short description for clarity (not needed for query)
        )
    """
    # Remove existing file to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE charges_modifications (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL,
            note TEXT
        );
        """
    )

    # Populate table with the values mentioned in the scenario
    data = [
        (2005, 7.0, "Recognised charges for modifications of option awards"),
        (2004, 3.0, "Recognised charges for modifications of option awards"),
        (2003, 2.3, "Recognised charges for modifications of option awards"),
    ]
    cur.executemany(
        "INSERT INTO charges_modifications (year, amount_million, note) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
