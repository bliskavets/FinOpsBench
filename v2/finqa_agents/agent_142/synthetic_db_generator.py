import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
This script creates a **minimal** sqlite database that contains just enough
information to solve the task:
    – The estimated future benefit payments of the qualified defined benefit
      pension plans for 2019 and for the aggregate period 2024-2028.

The database schema is intentionally simple at this stage – it will be expanded
in the augmented version.  For now we only create one table:

BenefitPayments(
    id          INTEGER PRIMARY KEY,
    plan_name   TEXT,           -- e.g. "qualified defined benefit pension plans"
    period      TEXT,           -- e.g. "2019" or "2024-2028"
    amount      REAL            -- payment amount in millions USD
)
"""

def create_connection(db_path: str):
    # delete existing db if present to start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE BenefitPayments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name TEXT NOT NULL,
            period TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )
    conn.commit()

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data derived from the scenario description
    payments = [
        {
            "plan_name": "qualified defined benefit pension plans",
            "period": "2019",
            "amount": 2350.0  # in millions USD
        },
        {
            "plan_name": "qualified defined benefit pension plans",
            "period": "2024-2028",
            "amount": 13670.0  # in millions USD (aggregate for the period)
        },

        # We can insert a couple of irrelevant rows to mimic a more realistic
        # environment.  They are NOT required for computing the correct answer
        # but are useful so that the database does not look trivially simple.
        {
            "plan_name": "retiree medical and life insurance plans",
            "period": "2019",
            "amount": 170.0
        },
        {
            "plan_name": "retiree medical and life insurance plans",
            "period": "2024-2028",
            "amount": 810.0
        },
    ]

    cur.executemany(
        """
        INSERT INTO BenefitPayments(plan_name, period, amount)
        VALUES (:plan_name, :period, :amount)
        """,
        payments,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite database will be saved"
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
