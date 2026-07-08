import argparse
import os
import sqlite3


def create_tables(cursor):
    """Create the minimal set of tables necessary to model the scenario."""
    # Stores the total year-over-year change in net cash used in investing activities
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS investing_activity_changes (
            year INTEGER PRIMARY KEY,
            total_increase_million REAL
        );
        """
    )

    # Stores individual drivers (causes) of that change for each year
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS investing_change_causes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            cause TEXT,
            amount_million REAL,
            FOREIGN KEY(year) REFERENCES investing_activity_changes(year)
        );
        """
    )


def populate_seed_data(cursor):
    """Insert the seed rows that are essential for answering the question."""
    # Total change for 2003
    cursor.execute(
        "INSERT INTO investing_activity_changes (year, total_increase_million) VALUES (?, ?);",
        (2003, 88.1),
    )

    # Two causes for that change
    cursor.execute(
        "INSERT INTO investing_change_causes (year, cause, amount_million) VALUES (?, ?, ?);",
        (2003, "construction expenditures", 57.4),
    )
    cursor.execute(
        "INSERT INTO investing_change_causes (year, cause, amount_million) VALUES (?, ?, ?);",
        (2003, "maturity of other temporary investments", 38.4),
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the investing-activity scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    # Re-create the DB file from scratch if it already exists
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_tables(cur)
    populate_seed_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
