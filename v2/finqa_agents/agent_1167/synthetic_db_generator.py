import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create an SQLite database populated with synthetic performance-return data needed for the task."""
    # Ensure the parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS performance_returns;")

    # Create table
    cur.execute(
        """
        CREATE TABLE performance_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date TEXT NOT NULL,   -- ISO format yyyy-mm-dd
            cumulative_value REAL NOT NULL
        );
        """
    )

    # Data to insert (entity, date, cumulative_value)
    data_rows = [
        # United Parcel Service Inc. (Class B)
        ("united parcel service inc.", "2011-12-31", 100.00),
        ("united parcel service inc.", "2012-12-31", 103.84),
        ("united parcel service inc.", "2013-12-31", 152.16),
        ("united parcel service inc.", "2014-12-31", 165.35),
        ("united parcel service inc.", "2015-12-31", 154.61),
        ("united parcel service inc.", "2016-12-31", 189.72),

        # S&P 500 Index (total return)
        ("standard & poor's 500 index", "2011-12-31", 100.00),
        ("standard & poor's 500 index", "2012-12-31", 115.99),
        ("standard & poor's 500 index", "2013-12-31", 153.54),
        ("standard & poor's 500 index", "2014-12-31", 174.54),
        ("standard & poor's 500 index", "2015-12-31", 176.94),
        ("standard & poor's 500 index", "2016-12-31", 198.09),

        # Dow Jones Transportation Average – included as distractor rows
        ("dow jones transportation average", "2011-12-31", 100.00),
        ("dow jones transportation average", "2012-12-31", 107.49),
        ("dow jones transportation average", "2013-12-31", 151.97),
        ("dow jones transportation average", "2014-12-31", 190.07),
        ("dow jones transportation average", "2015-12-31", 158.22),
        ("dow jones transportation average", "2016-12-31", 192.80),
    ]

    cur.executemany(
        "INSERT INTO performance_returns (entity, date, cumulative_value) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Synthetic DB generator for cumulative total shareholder return data."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the output SQLite database file.",
    )
    args = parser.parse_args()

    create_database(args.output)
