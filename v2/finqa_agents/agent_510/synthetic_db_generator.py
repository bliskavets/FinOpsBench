import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Creates a minimal SQLite database with the data necessary to answer the question.

    Tables
    -------
    1. free_cash_flow
        year INTEGER PRIMARY KEY
        free_cash_flow_millions REAL – company free cash flow for the year, stored in millions of USD

    2. capital_investments_plan
        year INTEGER PRIMARY KEY
        planned_investment_billions REAL – planned capital investment for the fiscal year, stored in billions of USD
    """

    # Remove existing db to ensure idempotency when re-running the generator
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE free_cash_flow (
            year INTEGER PRIMARY KEY,
            free_cash_flow_millions REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE capital_investments_plan (
            year INTEGER PRIMARY KEY,
            planned_investment_billions REAL
        );
        """
    )

    # Insert the data required for the task
    cur.execute(
        "INSERT INTO free_cash_flow (year, free_cash_flow_millions) VALUES (?, ?);",
        (2012, 1382.0),  # 2012 free cash flow in millions USD
    )

    cur.execute(
        "INSERT INTO capital_investments_plan (year, planned_investment_billions) VALUES (?, ?);",
        (2013, 3.6),  # 2013 planned capital investments in billions USD
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)
