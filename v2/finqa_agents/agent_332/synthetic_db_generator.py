import argparse
import sqlite3
from pathlib import Path

"""
This script generates a small SQLite database that stores the activity in the
accrual for fraud losses, fines and other charges (taken from the scenario).
Only the data necessary to answer the question is modelled.

Table: fraud_accrual_activity
------------------------------------------------------------
| id (INTEGER PK) | label TEXT | amount INTEGER |
------------------------------------------------------------

    label   – textual description of the activity line
    amount  – signed integer amount in thousands of USD

Rows inserted (amounts are exactly as in the scenario):
    1, 'balance at may 31 2012',  67436
    2, 'adjustments',            -31781
    3, 'subtotal',                35655
    4, 'payments',               -35655
    5, 'balance at may 31 2013',   2014

The database file is written to the path supplied via --output (default
"synthetic_finance.db").
"""

def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fraud_accrual_activity (
            id INTEGER PRIMARY KEY,
            label TEXT NOT NULL,
            amount INTEGER NOT NULL
        );
        """
    )

    # Clean previous contents (if re-running)
    cur.execute("DELETE FROM fraud_accrual_activity;")

    # Insert rows needed for the question
    rows = [
        (1, "balance at may 31 2012", 67436),
        (2, "adjustments", -31781),
        (3, "subtotal", 35655),
        (4, "payments", -35655),
        (5, "balance at may 31 2013", 2014),
    ]

    cur.executemany(
        "INSERT INTO fraud_accrual_activity (id, label, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
