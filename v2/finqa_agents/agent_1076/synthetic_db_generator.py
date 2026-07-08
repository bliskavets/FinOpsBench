import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table storing contribution expense for various employee benefit plans by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_contribution_expense (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            expense_millions REAL NOT NULL  -- expense expressed in millions of dollars
        );
        """
    )
    conn.commit()

def populate_seed_data(conn: sqlite3.Connection):
    """Populate the table with only the rows that are absolutely required to answer the question.
    We insert the contribution expense for the company 401(k) salary deferral program for 2005–2007.
    """
    rows = [
        ("401k salary deferral program", 2005, 5.2),
        ("401k salary deferral program", 2006, 5.7),
        ("401k salary deferral program", 2007, 5.7),
    ]
    conn.executemany(
        """
        INSERT INTO plan_contribution_expense (plan_name, fiscal_year, expense_millions)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Remove existing db to create a fresh one

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
