import argparse
import sqlite3
import os

# Raw data extracted from the scenario’s table (amounts are in millions of dollars)
DATA_2018_2017 = [
    ("commercial and similar letters of credit", 5461, 5000),
    ("one- to four-family residential mortgages", 2671, 2674),
    ("revolving open-end loans secured by one- to four-family residential properties", 11374, 12323),
    ("commercial real estate construction and land development", 11293, 11151),
    ("credit card lines", 696007, 678300),
    ("commercial and other consumer loan commitments", 288767, 272655),
    ("other commitments and contingencies", 3321, 3071),
    ("total", 1018894, 985174),
]


def create_database(db_path: str):
    """Create the sqlite database and populate it with the synthetic data."""

    # Remove existing file to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table. We only model the columns that are required for the task.
    cur.execute(
        """
        CREATE TABLE commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount_2018 INTEGER NOT NULL,  -- amount for December 31, 2018 (in millions of dollars)
            amount_2017 INTEGER NOT NULL   -- amount for December 31, 2017 (in millions of dollars)
        );
        """
    )

    # Insert the data rows
    for category, amount_2018, amount_2017 in DATA_2018_2017:
        cur.execute(
            "INSERT INTO commitments (category, amount_2018, amount_2017) VALUES (?, ?, ?);",
            (category, amount_2018, amount_2017),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB should be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
