import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the finance scenario
# Creates an SQLite database with the minimal structure necessary to answer the
# question about the net change in Level 3 total derivative balances for 2013.


def create_tables(conn: sqlite3.Connection):
    """Create the required tables inside the SQLite database."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            beginning_balance_mil REAL NOT NULL,
            ending_balance_mil REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with synthetic data mirroring the report excerpt."""
    rows = [
        # category, year, beginning_balance (in millions), ending_balance (in millions)
        ("interest_rates", 2013, -355, -86),
        ("credit", 2013, 6228, 4176),
        ("currencies", 2013, 35, -200),
        ("commodities", 2013, -304, 60),
        ("equities", 2013, -1248, -959),
        ("total_derivatives", 2013, 4356, 2991),
    ]
    conn.executemany(
        """
        INSERT INTO derivative_balances (category, year, beginning_balance_mil, ending_balance_mil)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(output_path))
    try:
        create_tables(conn)
        populate_data(conn)
        print(f"Synthetic database created at {output_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()