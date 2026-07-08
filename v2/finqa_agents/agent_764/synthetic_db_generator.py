import argparse
import os
import sqlite3
import sys


def build_database(db_path: str):
    """Create the SQLite database and populate it with synthetic data
    that are sufficient to answer the question.
    """
    # Make sure the target directory exists (helpful when a nested path is supplied)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove old DB when re-running to keep the script idempotent
    if os.path.isfile(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # We create a single table that contains the liquidity snapshot per year.
    # Only the column cash_and_equivalents is strictly necessary, but we add
    # the other columns from the narrative so that the DB looks realistic.
    cur.execute(
        """
        CREATE TABLE liquidity_snapshot (
            year INTEGER PRIMARY KEY,
            cash_and_equivalents INTEGER NOT NULL,  -- values are already in thousands as in the disclosure
            total_debt INTEGER,
            current_maturities INTEGER,
            capacity_under_credit_facilities INTEGER,
            availability_under_credit_facilities INTEGER,
            total_liquidity INTEGER
        );
        """
    )

    # Insert the two rows that matter for the question.
    data_rows = [
        # year, cash, total_debt, current_maturities, capacity, availability, total_liquidity
        (2016, 227400, 3365687, 68414, 2550000, 1019112, 1246512),
        (2015,  87397, 1599695, 57494, 1947000, 1337653, 1425050),
    ]
    cur.executemany(
        """
        INSERT INTO liquidity_snapshot (
            year, cash_and_equivalents, total_debt, current_maturities,
            capacity_under_credit_facilities, availability_under_credit_facilities, total_liquidity
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the liquidity scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
