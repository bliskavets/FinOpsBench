import argparse
import sqlite3
from datetime import datetime

def create_database(db_path: str):
    """Create a minimal sqlite database that contains the information
    required to infer the size of the total loan portfolio as of
    2014-12-31.  The information is stored in a table that shows, for a
    given snapshot date, (1) the outstanding balance of the home-equity
    loan portfolio (in billions) and (2) what percentage of the total
    loan portfolio that balance represents.  From these two columns the
    total loan portfolio can be derived by any client that has access to
    the data.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists to keep the script idempotent in repeated runs.
    cur.execute("DROP TABLE IF EXISTS home_equity_snapshot;")

    cur.execute(
        """
        CREATE TABLE home_equity_snapshot (
            snapshot_date TEXT NOT NULL,          -- ISO date string, e.g. 2014-12-31
            amount_billion REAL NOT NULL,         -- Home-equity portfolio size, in billions
            percentage_of_total REAL NOT NULL     -- What % of the total loan portfolio that represents
        );
        """
    )

    # Insert two sample snapshots so the DB looks more realistic.
    snapshots = [
        ("2013-12-31", 34.1, 17.0),  # fabricated but close to realistic
        ("2014-12-31", 34.7, 17.0),  # figures taken from the scenario text
    ]

    cur.executemany(
        "INSERT INTO home_equity_snapshot (snapshot_date, amount_billion, percentage_of_total) VALUES (?, ?, ?);",
        snapshots,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated sqlite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
