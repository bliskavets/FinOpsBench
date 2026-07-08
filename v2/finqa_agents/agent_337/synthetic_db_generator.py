import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create the synthetic finance SQLite database that stores cumulative TSR data."""
    # Remove database if it already exists (start clean)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough for the non-augmented environment.
    cur.execute(
        """
        CREATE TABLE performance_returns (
            date TEXT NOT NULL,
            entity TEXT NOT NULL,             -- e.g., 'PMI', 'S&P 500', 'Peer Group'
            cumulative_return REAL NOT NULL,  -- cumulative value of $100 investment
            PRIMARY KEY (date, entity)
        )
        """
    )

    # Populate table with the numbers from the scenario
    rows = [
        ("december 31 2012", "PMI", 100.0),
        ("december 31 2012", "Peer Group", 100.0),
        ("december 31 2012", "S&P 500", 100.0),
        ("december 31 2013", "PMI", 108.5),
        ("december 31 2013", "Peer Group", 122.8),
        ("december 31 2013", "S&P 500", 132.4),
        ("december 31 2014", "PMI", 106.2),
        ("december 31 2014", "Peer Group", 132.5),
        ("december 31 2014", "S&P 500", 150.5),
        ("december 31 2015", "PMI", 120.4),
        ("december 31 2015", "Peer Group", 143.5),
        ("december 31 2015", "S&P 500", 152.6),
        ("december 31 2016", "PMI", 130.8),
        ("december 31 2016", "Peer Group", 145.6),
        ("december 31 2016", "S&P 500", 170.8),
        ("december 31 2017", "PMI", 156.8),
        ("december 31 2017", "Peer Group", 172.7),
        ("december 31 2017", "S&P 500", 208.1),
    ]

    cur.executemany(
        "INSERT INTO performance_returns (date, entity, cumulative_return) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
