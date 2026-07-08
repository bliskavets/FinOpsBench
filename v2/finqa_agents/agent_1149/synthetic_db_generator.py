import argparse
import sqlite3
from pathlib import Path

# Data taken from the scenario description
HISTORICAL_RETURNS = [
    ("hum", "2012-12-31", 100),
    ("hum", "2013-12-31", 152),
    ("hum", "2014-12-31", 214),
    ("hum", "2015-12-31", 267),
    ("hum", "2016-12-31", 307),
    ("hum", "2017-12-31", 377),
    ("s&p 500", "2012-12-31", 100),
    ("s&p 500", "2013-12-31", 132),
    ("s&p 500", "2014-12-31", 150),
    ("s&p 500", "2015-12-31", 153),
    ("s&p 500", "2016-12-31", 171),
    ("s&p 500", "2017-12-31", 208),
    ("peer group", "2012-12-31", 100),
    ("peer group", "2013-12-31", 137),
    ("peer group", "2014-12-31", 175),
    ("peer group", "2015-12-31", 186),
    ("peer group", "2016-12-31", 188),
    ("peer group", "2017-12-31", 238),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Simple table to capture yearly total return index values for different symbols
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_return (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date TEXT NOT NULL,  -- stored as ISO string YYYY-MM-DD
            total_value REAL NOT NULL,
            UNIQUE(entity, date)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO total_return(entity, date, total_value) VALUES (?,?,?);",
        HISTORICAL_RETURNS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for stock return question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    # Ensure the directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
