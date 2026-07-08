import argparse
import sqlite3
from pathlib import Path


CITI_DATA = [
    ("31-dec-2010", "CITI", 100.00),
    ("30-dec-2011", "CITI", 55.67),
    ("31-dec-2012", "CITI", 83.81),
    ("31-dec-2013", "CITI", 110.49),
    ("31-dec-2014", "CITI", 114.83),
    ("31-dec-2015", "CITI", 110.14),
]

# Extra rows for other indices (not strictly needed for the answer but included for realism)
INDEX_DATA = [
    ("31-dec-2010", "SP500", 100.00),
    ("30-dec-2011", "SP500", 102.11),
    ("31-dec-2012", "SP500", 118.45),
    ("31-dec-2013", "SP500", 156.82),
    ("31-dec-2014", "SP500", 178.28),
    ("31-dec-2015", "SP500", 180.75),
    ("31-dec-2010", "SP_FIN", 100.00),
    ("30-dec-2011", "SP_FIN", 82.94),
    ("31-dec-2012", "SP_FIN", 106.84),
    ("31-dec-2013", "SP_FIN", 144.90),
    ("31-dec-2014", "SP_FIN", 166.93),
    ("31-dec-2015", "SP_FIN", 164.39),
]


def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic cumulative return data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to ensure idempotency during regeneration
    cur.execute("DROP TABLE IF EXISTS cumulative_returns")

    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            ticker TEXT NOT NULL,
            return_value REAL NOT NULL
        )
        """
    )

    # Insert data
    all_rows = CITI_DATA + INDEX_DATA
    cur.executemany(
        "INSERT INTO cumulative_returns (date, ticker, return_value) VALUES (?,?,?)",
        all_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()