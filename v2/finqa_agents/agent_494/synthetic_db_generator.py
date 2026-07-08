import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table capturing the “Other earnings” disclosure from the scenario
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_earnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,          -- e.g. interest_income, royalty_income, total
            fiscal_year INTEGER NOT NULL,    -- 2010, 2009, 2008
            amount_millions REAL NOT NULL    -- numeric value in millions USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal dataset required for the current question."""
    data = [
        # 2010 rows
        ("interest_income", 2010, 34.0),
        ("royalty_income", 2010, 58.0),
        ("share_of_net_earnings", 2010, 45.0),
        ("gain_on_sale_of_assets", 2010, 8.0),
        ("other", 2010, 69.0),
        ("total", 2010, 214.0),
        # 2009 rows (included for realism – not used for answer)
        ("interest_income", 2009, 28.0),
        ("royalty_income", 2009, 45.0),
        ("share_of_net_earnings", 2009, -5.0),
        ("gain_on_sale_of_assets", 2009, 36.0),
        ("other", 2009, 74.0),
        ("total", 2009, 178.0),
        # 2008 rows (included for realism)
        ("interest_income", 2008, 26.0),
        ("royalty_income", 2008, 52.0),
        ("share_of_net_earnings", 2008, 3.0),
        ("gain_on_sale_of_assets", 2008, 23.0),
        ("other", 2008, 61.0),
        ("total", 2008, 165.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO other_earnings (category, fiscal_year, amount_millions) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Other Earnings question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create.")
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re-)create the database from scratch
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()