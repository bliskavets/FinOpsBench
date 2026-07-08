import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a tiny synthetic finance database sufficient to answer the task.

    Schema:
        operating_cash_flow
            year INTEGER PRIMARY KEY
            net_cash_from_operating REAL   -- stored in millions (same as disclosure)
    """

    # Remove the file if it exists so that successive runs start cleanly.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single table needed for the question.
    cur.execute(
        """
        CREATE TABLE operating_cash_flow (
            year INTEGER PRIMARY KEY,
            net_cash_from_operating REAL
        );
        """
    )

    # Insert the relevant rows from the scenario (amounts in millions).
    cash_flow_data = [
        (2010, 3835.0),
        (2011, 7073.0),
        (2012, 7216.0),
    ]

    cur.executemany(
        "INSERT INTO operating_cash_flow (year, net_cash_from_operating) VALUES (?, ?);",
        cash_flow_data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
