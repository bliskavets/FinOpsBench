import argparse
import sqlite3


def create_tables(conn):
    cur = conn.cursor()
    # Table storing weighted average fair value of options granted by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn):
    """Populate the minimal set of rows needed to answer the question.

    We store weighted-average fair values for the relevant years 2008, 2009 and 2010.
    """
    data = [
        (2008, 5.73),
        (2009, 3.16),
        (2010, 3.82),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO option_fair_values (year, fair_value) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for option fair values.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    # (Re)create database
    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
