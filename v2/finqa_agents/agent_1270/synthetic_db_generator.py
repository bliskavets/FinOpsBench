import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create a synthetic SQLite database that stores the fair-value minus deposit
    differences for decommissioning trust funds for several companies and years.
    Only information required to answer the target question is modelled here.
    """

    # Remove existing database so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table capturing the difference (in millions of dollars) between
    # the fair value of securities and the amounts deposited plus earnings.
    cur.execute(
        """
        CREATE TABLE company_fair_value_diff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            diff_amount REAL NOT NULL  -- stored in millions of dollars
        )
        """
    )

    # Insert the figures given in the scenario’s table.
    data = [
        ("entergy arkansas", 2002, 35.3),
        ("entergy arkansas", 2001, 69.8),
        ("entergy gulf states", 2002, 1.4),
        ("entergy gulf states", 2001, 18.5),
        ("entergy louisiana", 2002, -0.3),
        ("entergy louisiana", 2001, 8.2),
        ("system energy", 2002, -14.5),
        ("system energy", 2001, -1.6),
    ]

    cur.executemany(
        "INSERT INTO company_fair_value_diff (company_name, year, diff_amount) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)
