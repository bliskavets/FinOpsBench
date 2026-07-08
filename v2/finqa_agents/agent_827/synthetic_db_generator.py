import argparse
import sqlite3
from pathlib import Path

# Raw numeric values extracted from the markdown table in the original scenario
FINANCIAL_DATA = [
    # year, revenue, operating_income, operating_margin_percent
    (2009, 1267, 203, 16.0),
    (2010, 2111, 234, 11.1),
    (2011, 4501, 448, 10.0),
]

def create_schema(conn: sqlite3.Connection):
    """Create database schema that models very basic financial statement data."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS company_financials (
            year INTEGER PRIMARY KEY,
            revenue REAL NOT NULL,
            operating_income REAL,
            operating_margin REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows that mirror the relevant portion of the scenario."""
    conn.executemany(
        """
        INSERT OR REPLACE INTO company_financials (year, revenue, operating_income, operating_margin)
        VALUES (?, ?, ?, ?);
        """,
        FINANCIAL_DATA,
    )
    conn.commit()


def generate_database(db_path: Path):
    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database containing simplified financial data necessary for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
