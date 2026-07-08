import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the SQLite database and populate it with the minimal data required
    to answer the question about average operating premises lease liabilities
    for 2014-2016.
    """

    # Remove existing DB if present to guarantee idempotency during tests
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table stores operating lease commitments by year (values in millions USD)
    cur.execute(
        """
        CREATE TABLE operating_premises_leases (
            year TEXT PRIMARY KEY,
            amount REAL -- in millions USD
        );
        """
    )

    # Insert rows exactly reflecting the source table from the scenario
    data = [
        ("2014", 672.0),
        ("2015", 656.0),
        ("2016", 621.0),
        ("2017", 554.0),
        ("2018", 481.0),
        ("thereafter", 2712.0),
    ]
    cur.executemany("INSERT INTO operating_premises_leases (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
