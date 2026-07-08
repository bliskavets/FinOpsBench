import argparse
import sqlite3
import os


def create_db(path: str):
    """Create a synthetic finance database containing option fair values for several years."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists to have a fresh creation every run
    cur.execute("DROP TABLE IF EXISTS option_fair_values;")

    # Create a simple table to hold weighted-average fair values of options by year
    cur.execute(
        """
        CREATE TABLE option_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL NOT NULL
        );
        """
    )

    # Insert the values derived from the scenario
    data = [
        (2014, 9.15),
        (2015, 10.67),
        (2016, 9.35),
    ]

    cur.executemany("INSERT INTO option_fair_values (year, fair_value) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for option fair values.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
