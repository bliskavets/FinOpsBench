import argparse
import os
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create a synthetic SQLite database that stores expected return rate ranges
    for various pension plans.  Only the information required to answer the
    question (the international plan range for fiscal 2013) is strictly
    necessary, but we also seed a few additional rows so that the database
    looks more realistic.
    """

    # If a file already exists at the target location, remove it so we start
    # with a clean slate.  This is handy during repeated executions.
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()

    # Connect to SQLite and create the schema.
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one table that contains the lower & upper expected return
    # rate bounds for each plan and fiscal year.
    cur.execute(
        """
        CREATE TABLE plan_expected_returns (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            plan_scope      TEXT    NOT NULL,   -- e.g. 'International', 'US Qualified'
            low_rate        REAL    NOT NULL,   -- lower bound of expected return (as a %)
            high_rate       REAL    NOT NULL    -- upper bound (if single point, same as low_rate)
        );
        """
    )

    # Insert the crucial row for the international plans (fiscal 2013).
    cur.execute(
        """
        INSERT INTO plan_expected_returns (fiscal_year, plan_scope, low_rate, high_rate)
        VALUES (?, ?, ?, ?);
        """,
        (2013, "International", 2.25, 7.00),
    )

    # A couple of extra, irrelevant rows to make the DB look more authentic.
    extra_rows = [
        (2013, "US Qualified", 7.50, 7.50),
        (2012, "International", 2.50, 6.75),
        (2014, "Domestic Supplemental", 3.25, 7.25),
    ]
    cur.executemany(
        """
        INSERT INTO plan_expected_returns (fiscal_year, plan_scope, low_rate, high_rate)
        VALUES (?, ?, ?, ?);
        """,
        extra_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file that will be generated.",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    create_database(args.output)
