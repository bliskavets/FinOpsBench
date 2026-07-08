import argparse
import sqlite3
import os


def create_connection(db_file: str):
    """Create a database connection to the SQLite database
       specified by db_file. If the file exists it will be overwritten
       to guarantee a clean deterministic state for every run.
    """
    # Always start with a fresh file so that repeated executions are idempotent
    if os.path.exists(db_file):
        os.remove(db_file)
    conn = sqlite3.connect(db_file)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()

    # A single table that stores information about average repurchase prices
    cur.execute(
        """
        CREATE TABLE stock_repurchase_average_prices (
            fiscal_year TEXT PRIMARY KEY,
            average_price REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows required to answer the question."""
    cur = conn.cursor()

    # Note: The narrative states that the average price of $37.59 relates to
    # shares repurchased during fiscal 2006 and fiscal 2005 collectively. To
    # keep the DB simple yet faithful, we store it under fiscal_year = '2005-2006'.
    rows = [
        ("2005-2006", 37.59),  # combined average for 2005 & 2006 repurchases
        ("2007", 34.27),       # average price during fiscal 2007 repurchases
    ]
    cur.executemany(
        "INSERT INTO stock_repurchase_average_prices (fiscal_year, average_price) VALUES (?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite DB file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
