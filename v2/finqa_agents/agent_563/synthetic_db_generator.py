import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the SQLite database and populate it with the minimal information
    required to answer the question about the net change in unrecognized tax
    benefits from 2007 to 2008.
    """
    # Ensure we start with a clean db every time the generator is run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table holds individual balance snapshots (amounts are in thousands of dollars)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrecognized_tax_benefits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,   -- fiscal year that the balance relates to
            balance_date TEXT NOT NULL,     -- textual description of the balance date
            balance_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert the two balance snapshots that are necessary for solving the task
    # Balance at June 1, 2007 (opening balance for fiscal 2008)
    cur.execute(
        """
        INSERT INTO unrecognized_tax_benefits (fiscal_year, balance_date, balance_thousands)
        VALUES (?, ?, ?);
        """,
        (2007, "balance at June 1 2007", 3760),
    )

    # Balance at May 31, 2008 (closing balance for fiscal 2008)
    cur.execute(
        """
        INSERT INTO unrecognized_tax_benefits (fiscal_year, balance_date, balance_thousands)
        VALUES (?, ?, ?);
        """,
        (2008, "balance at May 31 2008", 3713),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
