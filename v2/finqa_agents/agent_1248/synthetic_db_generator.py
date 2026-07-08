import argparse
import sqlite3
import os

def create_database(db_path: str):
    """Create the minimal SQLite database required to answer the question.

    Schema:
        long_term_borrowings
            year INTEGER PRIMARY KEY
            weighted_avg_coupon REAL               -- percentage figure, e.g., 4.4 for 4.4%
            effective_avg_after_swaps REAL         -- percentage figure, e.g., 2.3 for 2.3%
    """

    # Remove file if it already exists to get a clean build each time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE long_term_borrowings (
            year INTEGER PRIMARY KEY,
            weighted_avg_coupon REAL NOT NULL,
            effective_avg_after_swaps REAL NOT NULL
        );
        """
    )

    # Insert the rows strictly necessary to solve the task
    rows = [
        (2011, 4.0, 1.9),
        (2012, 4.4, 2.3),
        (2013, 4.4, 2.2),
    ]
    cur.executemany(
        "INSERT INTO long_term_borrowings (year, weighted_avg_coupon, effective_avg_after_swaps) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()