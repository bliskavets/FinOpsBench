import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator
---------------------------
This script creates **the minimal relational structure** that is necessary to
answer the question:

    "Considering the year 2008, what is the percentage of loans held-for-sale 
     in total loans?"

Schema (non-augmented version)
==============================
Table: nonrecurring_fair_value_changes
--------------------------------------------------
| year INTEGER  | category TEXT  | amount REAL |
--------------------------------------------------
• `year`      –  The fiscal year of the measurement.
• `category`  –  One of the line items appearing in the excerpt (e.g.,
                 "loans held-for-sale", "total loans", etc.).
• `amount`    –  The absolute value of the figure reported in the statement
                 (in millions USD).  Only the *absolute* number is stored –
                 the parentheses/negative sign that convey a loss in the
                 original disclosure are *not* retained because the question
                 concerns magnitudes, not direction.

For completeness – and to make sure that tools will need to filter out
irrelevant records later on – the generator also inserts the same set of
categories for the adjacent fiscal years 2007 and 2009.
"""

DATA = [
    # year, category, amount (in millions, absolute values)
    # 2009
    (2009, "loans retained",                     3550),
    (2009, "loans held-for-sale",                389),
    (2009, "total loans",                        3939),
    (2009, "other assets",                       104),
    (2009, "accounts payable and other liabilities", 31),
    # 2008
    (2008, "loans retained",                     1159),
    (2008, "loans held-for-sale",                2728),
    (2008, "total loans",                        3897),  # note: 3,897 aligns with the published total in the source excerpt
    (2008, "other assets",                       685),
    (2008, "accounts payable and other liabilities", 285),
    # 2007
    (2007, "loans retained",                     218),
    (2007, "loans held-for-sale",                502),
    (2007, "total loans",                        720),
    (2007, "other assets",                       161),
    (2007, "accounts payable and other liabilities", 2),
]

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nonrecurring_fair_value_changes (
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,
            amount   REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO nonrecurring_fair_value_changes (year, category, amount)
        VALUES (?, ?, ?);
        """,
        DATA,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path of the SQLite database file.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Remove old DB to ensure idempotency

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database successfully created at '{db_path}'.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
