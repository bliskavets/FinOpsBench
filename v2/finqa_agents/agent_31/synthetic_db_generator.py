import argparse
import sqlite3
from pathlib import Path

# Quarterly revenue percentage data extracted from the scenario table
RAW_DATA = {
    2016: {
        "first": 22,
        "second": 26,
        "third": 26,
        "fourth": 26,
    },
    2015: {
        "first": 22,
        "second": 25,
        "third": 26,
        "fourth": 27,
    },
    2014: {
        "first": 22,
        "second": 25,
        "third": 26,
        "fourth": 27,
    },
}


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_quarterly (
            year INTEGER NOT NULL,
            quarter TEXT NOT NULL CHECK(quarter IN ('first','second','third','fourth')),
            revenue_pct REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with synthetic data reflecting the scenario."""
    cur = conn.cursor()

    for year, quarters in RAW_DATA.items():
        for quarter, pct in quarters.items():
            cur.execute(
                """
                INSERT OR REPLACE INTO revenue_quarterly (year, quarter, revenue_pct)
                VALUES (?,?,?);
                """,
                (year, quarter, pct),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB containing quarterly revenue percentages."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove existing DB to start fresh

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
