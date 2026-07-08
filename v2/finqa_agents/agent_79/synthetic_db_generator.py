import sqlite3
import argparse

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains the financial
# information needed to answer the question about the percentage improvement
# of ATOI from 2013 to 2014. Only one table with three rows is required for the
# initial (non-augmented) environment.
# -----------------------------------------------------------------------------

def create_schema(conn):
    """Create the tables required for the scenario."""
    cur = conn.cursor()
    # A very small schema: one table that stores aggregated yearly figures.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            year                INTEGER PRIMARY KEY,
            third_party_sales   INTEGER,   -- in millions USD
            atoi                INTEGER    -- in millions USD
        );
        """
    )
    conn.commit()


def populate_data(conn):
    """Insert the synthetic data that mirrors the numeric values in the scenario."""
    data = [
        # year, third_party_sales, atoi
        (2013, 1951, 167),
        (2014, 2021, 180),
        (2015, 1882, 166),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO financials (year, third_party_sales, atoi)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    populate_data(conn)

    conn.close()


if __name__ == "__main__":
    main()
