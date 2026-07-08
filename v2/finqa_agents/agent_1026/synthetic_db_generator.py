import argparse
import sqlite3
from pathlib import Path


def create_synthetic_finance_db(db_path: str):
    """Create a local SQLite database with the minimal tables/rows needed
    to answer the question about future minimum rental payments.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that repeated runs are idempotent.
    cur.execute("DROP TABLE IF EXISTS OperatingLeasePayments")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE OperatingLeasePayments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year   TEXT    NOT NULL,
            amount_usd    INTEGER NOT NULL  -- stored in whole US dollars
        )
        """
    )

    # Insert the rows exactly as they appear in the disclosure.
    rows = [
        ("2016", 21780),
        ("2017", 16305),
        ("2018", 8670),
        ("2019", 4172),
        ("2020", 3298),
        ("later_years", 5263),  # amounts due after five years
        ("total", 59488),
    ]

    cur.executemany(
        "INSERT INTO OperatingLeasePayments (fiscal_year, amount_usd) VALUES (?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)
    print(f"Synthetic finance DB created at {args.output}")