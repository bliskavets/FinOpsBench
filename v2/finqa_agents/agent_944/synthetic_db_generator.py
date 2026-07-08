import argparse
import sqlite3

# Data extracted from scenario table (in millions USD)
RMS_NET_SALES = {
    2014: 8732,
    2015: 9091,
    2016: 13462,
}

def create_database(db_path: str):
    """Create SQLite database with RMS financial data needed for answering the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to keep things idempotent
    cur.execute("DROP TABLE IF EXISTS rms_financials")

    cur.execute(
        """
        CREATE TABLE rms_financials (
            year INTEGER PRIMARY KEY,
            net_sales_millions INTEGER -- stored already in millions USD
        )
        """
    )

    # Insert the required rows
    cur.executemany(
        "INSERT INTO rms_financials (year, net_sales_millions) VALUES (?, ?)",
        [(year, sales) for year, sales in RMS_NET_SALES.items()],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()