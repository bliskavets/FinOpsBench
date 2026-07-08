import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table storing daily closing prices for various securities / indices
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            trade_date TEXT NOT NULL,      -- ISO date YYYY-MM-DD
            close_price REAL NOT NULL,
            UNIQUE(symbol, trade_date)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert just enough rows to be able to answer the question.
    Prices correspond to the markdown table in the scenario description.
    """
    seed_rows = [
        # Series C (DISCK)
        ("DISCK", "2008-09-18", 100.00),
        ("DISCK", "2008-09-30", 88.50),
        ("DISCK", "2008-12-31", 83.69),
        # S&P 500 Index
        ("SP500", "2008-09-18", 100.00),
        ("SP500", "2008-09-30", 96.54),
        ("SP500", "2008-12-31", 74.86),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO daily_prices (symbol, trade_date, close_price) VALUES (?,?,?);",
        seed_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the environment")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()