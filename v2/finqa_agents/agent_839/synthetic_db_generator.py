import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create a SQLite database with the minimal structure needed to answer the
    question about principal repayments for 2008 vs 2009.
    """
    # Ensure the parent folder exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS principal_repayments")

    # Create the table
    cur.execute(
        """
        CREATE TABLE principal_repayments (
            year TEXT PRIMARY KEY,
            amount INTEGER  -- stored in whole dollars
        )
        """
    )

    # Populate the table with the values from the scenario
    repayments = [
        ("2008", 526768),
        ("2009", 478269),
        ("2010", 778320),
        ("2011", 1071195),
        ("2012", 609546),
        ("thereafter", 5473734),
    ]

    cur.executemany(
        "INSERT INTO principal_repayments (year, amount) VALUES (?, ?)", repayments
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for the principal repayment scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)
