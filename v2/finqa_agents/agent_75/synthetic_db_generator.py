import argparse
import sqlite3
from pathlib import Path


DDL = """
CREATE TABLE IF NOT EXISTS dividends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_per_share REAL NOT NULL,
    declaration_date TEXT NOT NULL,
    record_date TEXT NOT NULL,
    payment_date TEXT NOT NULL
);
"""

# Source data extracted from the scenario
DIVIDEND_ROWS = [
    {
        "amount_per_share": 0.0425,
        "declaration_date": "february 12 2014",
        "record_date": "february 25 2014",
        "payment_date": "march 10 2014",
    },
    {
        "amount_per_share": 0.0425,
        "declaration_date": "may 8 2014",
        "record_date": "may 27 2014",
        "payment_date": "june 10 2014",
    },
    {
        "amount_per_share": 0.0425,
        "declaration_date": "july 31 2014",
        "record_date": "august 25 2014",
        "payment_date": "september 10 2014",
    },
    {
        "amount_per_share": 0.0675,
        "declaration_date": "november 6 2014",
        "record_date": "november 25 2014",
        "payment_date": "december 10 2014",
    },
]


def build_database(db_path: Path):
    """Create the SQLite database and populate it with the dividend data."""

    if db_path.exists():
        db_path.unlink()  # Start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(DDL)

    # Populate data
    for row in DIVIDEND_ROWS:
        cur.execute(
            """
            INSERT INTO dividends (amount_per_share, declaration_date, record_date, payment_date)
            VALUES (?, ?, ?, ?)
            """,
            (
                row["amount_per_share"],
                row["declaration_date"],
                row["record_date"],
                row["payment_date"],
            ),
        )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
