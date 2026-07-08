import argparse
import sqlite3


def create_tables(conn: sqlite3.Connection):
    """Create the minimal set of tables required for the scenario."""
    cur = conn.cursor()
    # Table holding the year-end balances of unrecognized tax benefits
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS UnrecognizedTaxBenefits (
            year INTEGER PRIMARY KEY,
            balance_at_december_31 INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data that will be used to answer the question."""
    data = [
        (2016, 352),
        (2017, 348),
        (2018, 463),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO UnrecognizedTaxBenefits (year, balance_at_december_31) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for unrecognized tax benefit scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite database will be stored.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
