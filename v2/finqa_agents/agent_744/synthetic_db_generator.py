import argparse
import sqlite3
from datetime import datetime

def create_db(db_path: str):
    """Create a minimal synthetic finance database that stores liability balances
    across different dates. Only the records that are strictly required to
    compute the change in liability balance during 2014 are inserted.

    Schema:
        exit_cost_liabilities(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,   -- ISO-formatted date string YYYY-MM-DD
            liability_balance INTEGER NOT NULL  -- balance in millions USD
        )
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so running the generator twice resets the DB
    cur.execute("DROP TABLE IF EXISTS exit_cost_liabilities")

    # Create the table
    cur.execute(
        """
        CREATE TABLE exit_cost_liabilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            liability_balance INTEGER NOT NULL
        )
        """
    )

    # Insert the two key rows for 2014 and a couple of distractor rows for 2015
    sample_rows = [
        ("2014-01-01", 308),  # opening balance 2014
        ("2014-12-31", 270),  # closing balance 2014
        # Extra (not required, but keeps the DB looking realistic)
        ("2015-01-01", 270),
        ("2015-12-31", 54),
    ]

    cur.executemany(
        "INSERT INTO exit_cost_liabilities (report_date, liability_balance) VALUES (?, ?)",
        sample_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for liability balance scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
