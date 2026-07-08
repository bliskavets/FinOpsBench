import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create an SQLite database containing the minimal schema needed to answer
    the question about the ratio of basis-point increases (2010 vs 2009).
    """
    # Remove an existing DB so that re-running the script resets the content
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table that stores the sensitivity of the firm’s debit valuation
    # adjustment (DVA) to a one-basis-point parallel shift in the firm’s credit
    # curve for different years.
    cur.execute(
        """
        CREATE TABLE credit_spread_sensitivity (
            year INTEGER PRIMARY KEY,
            basis_point_increase REAL -- dollar impact in millions
        );
        """
    )

    # Insert the two rows that are required to compute the desired ratio.
    data = [
        (2009, 39.0),  # 2009 value ($39 million)
        (2010, 35.0),  # 2010 value ($35 million)
    ]
    cur.executemany(
        "INSERT INTO credit_spread_sensitivity (year, basis_point_increase) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
