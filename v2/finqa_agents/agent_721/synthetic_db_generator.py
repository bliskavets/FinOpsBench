import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()

    # Table holds the historical cumulative return index value for a company on a given report date
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_cumulative_return (
            company TEXT NOT NULL,
            report_date TEXT NOT NULL,   -- ISO format YYYY-MM-DD
            index_value REAL NOT NULL,
            PRIMARY KEY (company, report_date)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the table with the values needed to compute ROI for Applied Materials."""
    data = [
        ("Applied Materials", "2012-10-28", 100.00),
        ("Applied Materials", "2013-10-27", 171.03),
        ("Applied Materials", "2014-10-26", 207.01),
        ("Applied Materials", "2015-10-25", 165.34),
        ("Applied Materials", "2016-10-30", 293.64),
        ("Applied Materials", "2017-10-29", 586.91),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO stock_cumulative_return (company, report_date, index_value)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()