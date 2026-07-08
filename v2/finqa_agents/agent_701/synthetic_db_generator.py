import argparse
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database reflecting the scenario information.

    Tables
    ------
    stock_option_cash
        year INTEGER PRIMARY KEY
        cash_million REAL  -- cash received from exercise of stock options in that year (USD millions)
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS stock_option_cash")

    # Create the table
    cur.execute(
        """
        CREATE TABLE stock_option_cash (
            year INTEGER PRIMARY KEY,
            cash_million REAL
        )
        """
    )

    # Insert the relevant data points from the scenario
    data = [
        (2011, 116.0),
        (2012, 440.0),
        (2013, 827.0),
    ]
    cur.executemany("INSERT INTO stock_option_cash (year, cash_million) VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for stock-based compensation scenario"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
