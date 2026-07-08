import argparse
import sqlite3
from pathlib import Path

# Hard-coded snapshot of the performance table from the scenario.  
# Only the information that is needed to answer the question is stored.
DATA = [
    # index_name, date (ISO), cumulative_value
    ("s&p 500 index", "2010-10-31", 100.00),
    ("s&p 500 index", "2011-10-30", 108.09),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_performance (
            index_name TEXT NOT NULL,
            date TEXT NOT NULL,            -- ISO date string for simplicity
            cumulative_value REAL NOT NULL,
            PRIMARY KEY (index_name, date)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO index_performance (index_name, date, cumulative_value)
        VALUES (?, ?, ?);
        """,
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # fresh build each time

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
