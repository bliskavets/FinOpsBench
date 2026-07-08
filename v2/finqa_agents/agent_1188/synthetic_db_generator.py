import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the synthetic finance SQLite database and populate it with the
    minimum data needed to answer the question about the S&P 500 growth rate
    between 2011 and 2016.
    """
    # Remove existing DB if present so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table for yearly index closing values (rebased to 100)
    cur.execute(
        """
        CREATE TABLE index_yearly_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Insert the values exactly as they appear in the scenario table
    data = [
        ("S&P 500", 2011, 100.00),
        ("S&P 500", 2012, 116.00),
        ("S&P 500", 2013, 153.57),
        ("S&P 500", 2014, 174.60),
        ("S&P 500", 2015, 177.01),
        ("S&P 500", 2016, 198.18),

        # A few extra rows for realism, though they are not needed to answer
        # the specific question
        ("Loews Common Stock", 2011, 100.00),
        ("Loews Common Stock", 2012, 108.91),
        ("Loews Common Stock", 2013, 129.64),
        ("Loews Common Stock", 2014, 113.59),
        ("Loews Common Stock", 2015, 104.47),
        ("Loews Common Stock", 2016, 128.19),
    ]

    cur.executemany(
        "INSERT INTO index_yearly_values (index_name, year, value) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance database for the agent environment",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
