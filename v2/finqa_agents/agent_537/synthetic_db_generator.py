import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the scenario."""
    cur = conn.cursor()

    # One table holding annual cumulative return figures (indexed to 100 in 2013)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS annual_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            return_value REAL NOT NULL,
            UNIQUE(series_name, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rows that are required to answer the question."""
    data = {
        "apple inc .": {
            2013: 100,
            2014: 149,
            2015: 173,
            2016: 174,
            2017: 242,
            2018: 359,
        },
        "s&p 500 index": {
            2013: 100,
            2014: 120,
            2015: 119,
            2016: 137,
            2017: 163,
            2018: 192,
        },
        "s&p information technology index": {
            2013: 100,
            2014: 129,
            2015: 132,
            2016: 162,
            2017: 209,
            2018: 275,
        },
        "dow jones u.s . technology supersector index": {
            2013: 100,
            2014: 130,
            2015: 130,
            2016: 159,
            2017: 203,
            2018: 266,
        },
    }

    cur = conn.cursor()
    for series, yearly_vals in data.items():
        for yr, val in yearly_vals.items():
            cur.execute(
                """
                INSERT OR REPLACE INTO annual_returns (series_name, year, return_value)
                VALUES (?, ?, ?);
                """,
                (series, yr, val),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for Apple performance question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
