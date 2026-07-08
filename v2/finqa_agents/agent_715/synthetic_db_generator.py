import argparse
import sqlite3
import os


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table storing annual personal-injury related expenses (in million USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS personal_injury_expenses (
            year INTEGER PRIMARY KEY,
            expense_musd REAL NOT NULL
        );
        """
    )

    # Table storing accrued liabilities for personal injury claims (in million USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS personal_injury_accrued_liabilities (
            year INTEGER PRIMARY KEY,
            liability_musd REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Populate expenses table
    expense_rows = [
        (2004, 288.0),
        (2005, 247.0),
        (2006, 240.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO personal_injury_expenses (year, expense_musd) VALUES (?, ?);",
        expense_rows,
    )

    # Populate accrued liabilities table
    liability_rows = [
        (2005, 619.0),
        (2006, 631.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO personal_injury_accrued_liabilities (year, liability_musd) VALUES (?, ?);",
        liability_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database for personal injury expense scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )

    args = parser.parse_args()

    # Ensure the directory exists
    db_path = args.output
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        populate_data(conn)
        print(f"Synthetic finance database generated at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()