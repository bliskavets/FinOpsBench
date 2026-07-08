import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a simple SQLite database with the minimal information
    required to answer the question about 2013 cash-flow retention.
    """

    # Remove existing DB if present so that reruns create a fresh copy
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table structure
    # ------------------------------------------------------------------
    # The table 'financials' captures, for each year, the two figures
    # needed for this task:
    #   1. net_cash_from_operations
    #   2. cash_flow (our custom non-GAAP measure)
    #
    # Storing both numbers side-by-side keeps the first version of the
    # environment intentionally straightforward.  In the augmented
    # version we will normalize / denormalize this data further to make
    # the reasoning path longer.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financials (
            year INTEGER PRIMARY KEY,
            net_cash_from_operations REAL NOT NULL,
            cash_flow               REAL NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate the table with the three years supplied in the narrative
    # ------------------------------------------------------------------
    rows = [
        (2013, 1807.0, 1170.0),
        (2012, 1758.0, 1225.0),
        (2011, 1595.0, 1001.0),
    ]
    cur.executemany("INSERT INTO financials VALUES (?, ?, ?)", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)
