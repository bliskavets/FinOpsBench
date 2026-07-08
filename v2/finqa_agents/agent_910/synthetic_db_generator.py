import argparse
import sqlite3

"""
This script creates a very small SQLite database that holds the factual
numbers required to decide whether the 1st-quarter *high share price* **and**
the *dividend paid per share* were higher than those of the 4th quarter for the
period "year ended December 31 2011".

Schema (concise – only what is strictly necessary at this stage):
-----------------------------------------------------------------
quarters
    id            INTEGER PRIMARY KEY
    fiscal_year   INTEGER            -- e.g. 2011
    quarter       TEXT               -- "1st", "2nd", ...
    high_price    REAL               -- highest sale price that quarter
    low_price     REAL               -- lowest sale price that quarter
    dividend      REAL               -- dividend paid per share that quarter
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarters (
            id INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL,
            quarter TEXT NOT NULL,
            high_price REAL NOT NULL,
            low_price REAL NOT NULL,
            dividend REAL NOT NULL,
            UNIQUE(fiscal_year, quarter)
        );
        """
    )
    conn.commit()


def populate_2011_data(conn: sqlite3.Connection):
    """Insert the 2011 quarterly figures that appear in the scenario/table."""
    rows = [
        # quarter, high, low, dividend
        (2011, "1st", 93.53, 82.12, 0.69),
        (2011, "2nd", 98.42, 86.85, 0.69),
        (2011, "3rd", 98.77, 72.85, 0.69),
        (2011, "4th", 84.30, 68.39, 0.69),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR IGNORE INTO quarters (fiscal_year, quarter, high_price, low_price, dividend)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Vornado scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_2011_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
