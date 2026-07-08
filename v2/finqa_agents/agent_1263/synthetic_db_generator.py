import argparse
import sqlite3
from datetime import date

def create_database(db_path: str):
    """Creates a minimal SQLite database containing the information
    necessary to compute the net change in unrecognized tax benefits
    between 2006 and 2007.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefits")

    # Table holds the balance (in millions) at the fiscal year-end date.
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,              -- e.g. 2006, 2007
            fiscal_year_end DATE NOT NULL,            -- e.g. 2006-12-31
            balance_millions REAL NOT NULL            -- balance in millions of USD
        )
        """
    )

    # Insert the relevant rows for the task.
    rows = [
        (2006, "2006-12-31", 21.3),  # balance as of December 31, 2006
        (2007, "2007-12-29", 18.7)   # balance as of December 29, 2007
    ]
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits (fiscal_year, fiscal_year_end, balance_millions) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
