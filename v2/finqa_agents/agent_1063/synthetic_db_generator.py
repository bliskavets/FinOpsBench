import argparse
import sqlite3
from pathlib import Path

# Financial data for the MFC business segment extracted from the scenario’s table
DATA = [
    # year, net_sales (in millions USD), operating_profit (in millions USD), operating_margin_pct, backlog_year_end (in millions USD)
    (2011, 7463, 1069, 14.3, 14400),
    (2012, 7457, 1256, 16.8, 14700),
    (2013, 7757, 1431, 18.4, 15000),
]

def create_database(db_path: Path):
    """Create a SQLite database with a single table holding the necessary MFC financials."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any existing table to make reruns idempotent
    cur.execute("DROP TABLE IF EXISTS mfc_financials")

    # Simple schema sufficient for the current question; extra fields leave room for future complexity
    cur.execute(
        """
        CREATE TABLE mfc_financials (
            fiscal_year       INTEGER PRIMARY KEY,
            net_sales         REAL,
            operating_profit  REAL,
            operating_margin  REAL,   -- stored as percent, e.g., 18.4 represents 18.4%
            backlog_year_end  REAL
        )
        """
    )

    # Insert the rows
    cur.executemany(
        "INSERT INTO mfc_financials VALUES (?, ?, ?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for MFC case study")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
