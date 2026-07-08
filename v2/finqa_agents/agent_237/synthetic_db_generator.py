import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create the synthetic finance database with the minimal data needed to answer the task.

    Schema:
        valuation_allowance_balances
            id INTEGER PRIMARY KEY
            period TEXT            -- e.g. "balance at may 31 2014"
            amount INTEGER         -- signed integer, in thousands
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS valuation_allowance_balances")

    # Create table
    cur.execute(
        """
        CREATE TABLE valuation_allowance_balances (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            period  TEXT NOT NULL,
            amount  INTEGER NOT NULL
        )
        """
    )

    # Insert only the data required for the question (extra data will be added in the augmented version).
    data = [
        ("balance at may 31 2014", -7199),
        ("balance at may 31 2015", -3823),
    ]

    cur.executemany(
        "INSERT INTO valuation_allowance_balances (period, amount) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic sqlite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
