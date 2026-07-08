import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Creates an SQLite database with the minimal schema needed to answer the question.

    The database contains a single table `mfc_financials` with the backlog at year-end
    for the years 2011–2013. Additional columns are included for future extensibility
    but are not strictly necessary to compute the requested average backlog.
    """

    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to allow regeneration
    cur.execute("DROP TABLE IF EXISTS mfc_financials;")

    # Create table
    cur.execute(
        """
        CREATE TABLE mfc_financials (
            year INTEGER PRIMARY KEY,
            net_sales INTEGER,          -- in millions USD
            operating_profit INTEGER,   -- in millions USD
            operating_margin REAL,      -- percent
            backlog_year_end INTEGER    -- in millions USD
        );
        """
    )

    # Insert the rows for 2011–2013 as per the scenario table
    financial_rows = [
        (2011, 7463, 1069, 14.3, 14400),
        (2012, 7457, 1256, 16.8, 14700),
        (2013, 7757, 1431, 18.4, 15000),
    ]

    cur.executemany(
        "INSERT INTO mfc_financials (year, net_sales, operating_profit, operating_margin, backlog_year_end)"
        " VALUES (?, ?, ?, ?, ?);",
        financial_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the MFC scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
