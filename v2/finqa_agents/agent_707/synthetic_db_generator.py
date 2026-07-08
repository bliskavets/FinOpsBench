import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: str):
    """Create an SQLite database that models the lease–expense excerpt needed
    to answer the question about *minimum rental* change between 2006 and 2008.
    Only the minimal structure required for the task is created at this stage.
    """

    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table for idempotency if the script is run multiple times
    cur.execute("DROP TABLE IF EXISTS OperatingLeaseExpense;")

    cur.execute(
        """
        CREATE TABLE OperatingLeaseExpense (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Populate the table with the figures extracted from the scenario
    lease_rows = [
        (2006, "minimum rental", 172.0),
        (2007, "minimum rental", 209.0),
        (2008, "minimum rental", 245.0),
        # We deliberately insert a few other, non-relevant rows to make the DB
        # look a bit more realistic. These are **not** required to compute the
        # final answer but help illustrate potential future extensions.
        (2006, "contingent rental", 28.0),
        (2007, "contingent rental", 33.0),
        (2008, "contingent rental", 22.0),
    ]

    cur.executemany(
        "INSERT INTO OperatingLeaseExpense (year, metric, amount_millions) VALUES (?, ?, ?);",
        lease_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)

    print(f"Synthetic finance database has been generated at: {args.output}")
