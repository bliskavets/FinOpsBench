import argparse
import sqlite3
from pathlib import Path


"""
synthetic_db_generator.py
-------------------------
This script creates a **minimal** SQLite database that contains exactly the
information required to answer the question:

    "What was the percentage change in the allowance for doubtful accounts
    from 2006 to 2007?"

The relevant data points are the ending allowance balances for FY-2006 and
FY-2007.  For completeness – and to mirror the original table in the scenario –
we also include FY-2005 and the other movements (beginning balance, charges,
deductions).  The schema, however, is intentionally compact:

    allowance_for_doubtful_accounts
        year                INTEGER  PRIMARY KEY
        beginning_balance    REAL
        charged              REAL
        deductions           REAL
        ending_balance       REAL

The script is idempotent: an existing file will be overwritten.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# Data pulled from scenario table (in millions).
RAW_DATA = [
    # year, beginning, charged, deductions, ending
    (2005, 47, 8, -9, 46),
    (2006, 46, 17, -11, 52),
    (2007, 52, 12, -17, 47),
]


def build_database(db_path: str) -> None:
    """Create SQLite DB and populate it with the RAW_DATA."""
    # Ensure parent directory exists.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database.
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop the table if it exists to keep the script idempotent.
        cur.execute("DROP TABLE IF EXISTS allowance_for_doubtful_accounts")

        # Create table.
        cur.execute(
            """
            CREATE TABLE allowance_for_doubtful_accounts (
                year INTEGER PRIMARY KEY,
                beginning_balance REAL,
                charged REAL,
                deductions REAL,
                ending_balance REAL
            )
            """
        )

        # Insert rows.
        cur.executemany(
            """
            INSERT INTO allowance_for_doubtful_accounts
            (year, beginning_balance, charged, deductions, ending_balance)
            VALUES (?, ?, ?, ?, ?)
            """,
            RAW_DATA,
        )
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
