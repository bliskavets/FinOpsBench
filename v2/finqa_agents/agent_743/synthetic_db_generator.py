import argparse
import sqlite3
import os


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create tables needed for the task."""
    cur = conn.cursor()
    # Drop the table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS index_performance")

    cur.execute(
        """
        CREATE TABLE index_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the synthetic data extracted from the scenario."""
    data = [
        # JPMorgan Chase (we include it to act as noise ‑ not required for the answer)
        ("jpmorgan_chase", 2012, 100.00),
        ("jpmorgan_chase", 2013, 136.71),
        ("jpmorgan_chase", 2014, 150.22),
        ("jpmorgan_chase", 2015, 162.79),
        ("jpmorgan_chase", 2016, 219.06),
        ("jpmorgan_chase", 2017, 277.62),
        # KBW Bank Index – the one of interest
        ("kbw_bank_index", 2012, 100.00),
        ("kbw_bank_index", 2013, 137.76),
        ("kbw_bank_index", 2014, 150.66),
        ("kbw_bank_index", 2015, 151.39),
        ("kbw_bank_index", 2016, 194.55),
        ("kbw_bank_index", 2017, 230.72),
        # S&P Financial Index – the other one of interest
        ("sp_financial_index", 2012, 100.00),
        ("sp_financial_index", 2013, 135.59),
        ("sp_financial_index", 2014, 156.17),
        ("sp_financial_index", 2015, 153.72),
        ("sp_financial_index", 2016, 188.69),
        ("sp_financial_index", 2017, 230.47),
        # S&P 500 Index – extra distraction data
        ("sp_500_index", 2012, 100.00),
        ("sp_500_index", 2013, 132.37),
        ("sp_500_index", 2014, 150.48),
        ("sp_500_index", 2015, 152.55),
        ("sp_500_index", 2016, 170.78),
        ("sp_500_index", 2017, 208.05),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO index_performance (index_name, year, value) VALUES (?, ?, ?)", data
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
