import argparse
import os
import sqlite3


def build_database(db_path: str):
    """Create a SQLite database holding minimal data required to calculate the
    ratio of floating-rate notes for 2016 vs 2017.
    """
    # If a database already exists at the given path, remove it to start clean
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table capturing the size (in millions) of floating-rate notes by year
    cur.execute(
        """
        CREATE TABLE floating_rate_notes (
            fiscal_year   INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # Insert the two figures explicitly mentioned in the scenario
    rows = [
        (2016, 126),  # $126 million in 2016
        (2017, 96),   # $96 million in 2017
    ]
    cur.executemany("INSERT INTO floating_rate_notes VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for contractual-obligation scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()