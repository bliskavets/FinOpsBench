import argparse
import sqlite3

BALANCE_SHEET_ROWS = [
    # (item, year, value in millions USD)
    ("cash_cash_equivalents_and_marketable_securities", 2014, 1667.2),
    ("cash_cash_equivalents_and_marketable_securities", 2013, 1642.1),
    ("short_term_borrowings", 2014, 107.2),
    ("short_term_borrowings", 2013, 179.1),
    ("current_portion_of_long_term_debt", 2014, 2.1),
    ("current_portion_of_long_term_debt", 2013, 353.6),
    ("long_term_debt", 2014, 1623.5),
    ("long_term_debt", 2013, 1129.8),
    ("total_debt", 2014, 1732.8),
    ("total_debt", 2013, 1662.5),
]


def create_database(path: str):
    """Create the SQLite database and populate it with synthetic balance sheet data."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS balance_sheet")

    cur.execute(
        """
        CREATE TABLE balance_sheet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO balance_sheet (item, year, value) VALUES (?, ?, ?)",
        BALANCE_SHEET_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()