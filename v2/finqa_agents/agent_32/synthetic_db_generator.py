import argparse
import os
import sqlite3


FEE_DATA = [
    # year, fee_type, amount (in millions)
    (2016, "management", 4.5),
    (2016, "leasing", 2.4),
    (2016, "construction_and_development", 8.0),
    (2015, "management", 6.8),
    (2015, "leasing", 3.0),
    (2015, "construction_and_development", 6.1),
    (2014, "management", 8.5),
    (2014, "leasing", 3.4),
    (2014, "construction_and_development", 5.8),
]


def create_database(db_path: str) -> None:
    """Create the SQLite database and populate it with the fee data."""
    # Remove existing db to start fresh each time (handy for re-runs during testing)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            fee_type TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert fee rows
    cur.executemany(
        "INSERT INTO fees (year, fee_type, amount) VALUES (?, ?, ?);",
        FEE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database containing fee information."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
