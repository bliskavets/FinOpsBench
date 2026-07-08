import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create database schema needed for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shareholder_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            UNIQUE(entity_name, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal data required to answer the ROI question."""
    data = {
        "state street corporation": {
            2007: 100.0,
            2008: 49.0,
            2009: 55.0,
            2010: 58.0,
            2011: 52.0,
            2012: 61.0,
        },
        "s&p 500 index": {
            2007: 100.0,
            2008: 63.0,
            2009: 80.0,
            2010: 92.0,
            2011: 94.0,
            2012: 109.0,
        },
        "s&p financial index": {
            2007: 100.0,
            2008: 45.0,
            2009: 52.0,
            2010: 59.0,
            2011: 49.0,
            2012: 63.0,
        },
    }

    cur = conn.cursor()
    for entity, yearly_values in data.items():
        for yr, val in yearly_values.items():
            cur.execute(
                """
                INSERT OR IGNORE INTO shareholder_returns (entity_name, year, value)
                VALUES (?, ?, ?);
                """,
                (entity, yr, val),
            )
    conn.commit()


def build_database(db_path: Path):
    """Create and populate the SQLite database."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))