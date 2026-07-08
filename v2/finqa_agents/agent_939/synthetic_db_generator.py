import argparse
import sqlite3

"""
Synthetic database generator for the financial scenario.
Creates a minimal SQLite database that contains the data required to
compute the growth rate of pre-tax earnings in 2011 (vs 2010).

The schema is purposely simple at this stage – a single table that
lists the numeric value of a metric for a given year.  Augmented
versions in later steps will enrich this.
"""

def create_schema(conn):
    cur = conn.cursor()
    # A very small schema – one row per (metric, year)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric TEXT NOT NULL,
            year   INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (metric, year)
        );
        """
    )
    conn.commit()


def populate_data(conn):
    """Insert only the rows needed to answer the question."""
    data = [
        ("pre_tax_earnings", 2010, 6802.0),
        ("pre_tax_earnings", 2011, 4443.0),
        ("pre_tax_earnings", 2012, 5644.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financial_metrics(metric, year, amount) VALUES(?,?,?);",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance SQLite database necessary for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written.")
    args = parser.parse_args()
    main(args.output)
