import argparse
import sqlite3
from pathlib import Path


SPACE_SYSTEMS_DATA = [
    # year, net_sales, operating_profit, operating_margin_percent, backlog_end_year
    (2016, 9409, 1289, 13.7, 18900),
    (2015, 9105, 1171, 12.9, 17400),
    (2014, 9202, 1187, 12.9, 20300),
]


def create_db(db_path: Path):
    """Create a minimal sqlite database able to answer the average operating profit question."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table is enough for the initial (non-augmented) environment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS space_systems_financials (
            year INTEGER PRIMARY KEY,
            net_sales REAL,
            operating_profit REAL,
            operating_margin REAL,
            backlog_end_year REAL
        );
        """
    )

    # Insert the known rows
    cur.executemany(
        """INSERT OR REPLACE INTO space_systems_financials
            (year, net_sales, operating_profit, operating_margin, backlog_end_year)
            VALUES (?, ?, ?, ?, ?)
        """,
        SPACE_SYSTEMS_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure fresh build each time

    create_db(db_path)


if __name__ == "__main__":
    main()
