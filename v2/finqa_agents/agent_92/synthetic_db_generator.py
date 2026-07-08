import argparse
import sqlite3
from pathlib import Path


def create_financials_table(conn: sqlite3.Connection):
    """Create the minimal table that contains the data required to compute the
    number of outstanding shares for the question at hand.
    Columns:
        - year: INTEGER, the fiscal year
        - net_income_mil: REAL, net income as reported (in millions)
        - basic_eps: REAL, basic earnings per share as reported
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            year INTEGER NOT NULL,
            net_income_mil REAL NOT NULL,
            basic_eps REAL NOT NULL,
            PRIMARY KEY (year)
        );
        """
    )


def populate_core_data(conn: sqlite3.Connection):
    """Insert the core row that is necessary to answer the question (year 2005)."""
    data = {
        "year": 2005,
        "net_income_mil": 838.0,  # in millions
        "basic_eps": 2.53,         # as reported
    }

    conn.execute(
        """
        INSERT OR REPLACE INTO financials (year, net_income_mil, basic_eps)
        VALUES (:year, :net_income_mil, :basic_eps);
        """,
        data,
    )


def generate_database(db_path: Path):
    with sqlite3.connect(db_path) as conn:
        # Speed-friendly write settings; not really important for this tiny DB but good hygiene.
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=OFF;")

        create_financials_table(conn)
        populate_core_data(conn)

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_database(db_path)


if __name__ == "__main__":
    main()
