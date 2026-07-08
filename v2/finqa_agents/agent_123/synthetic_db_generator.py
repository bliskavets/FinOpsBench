import argparse
import sqlite3

"""
This script generates a minimal synthetic SQLite database that contains the
information required to answer the question:
    "What is the growth rate of the operating income from 2013 to 2014?"

Schema design (kept intentionally simple for the base environment):
-------------------------------------------------------------------
Table: financials
    year   INTEGER     -- fiscal year (e.g., 2014)
    metric TEXT        -- name of the financial metric (e.g., 'operating_income')
    value  REAL        -- numeric value of the metric for the given year

Only the rows necessary for the task are created, but the structure allows for
future extension (additional years or metrics) in the augmented version.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_database(db_path: str = DEFAULT_DB_PATH):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to ensure idempotency when re-running the generator
    cur.execute("DROP TABLE IF EXISTS financials;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE financials (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the operating income figures extracted from the scenario
    financial_rows = [
        (2014, "operating_income", 1648.0),
        (2013, "operating_income", 1540.0),
        # Adding another year to make the table look realistic
        (2012, "operating_income", 1493.0),
    ]

    cur.executemany(
        "INSERT INTO financials (year, metric, value) VALUES (?, ?, ?);",
        financial_rows,
    )

    # Commit and close connection
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
