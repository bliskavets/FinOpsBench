import argparse
import sqlite3
import os

"""
This script generates a **minimal** SQLite database that contains exactly the
information required to answer the question:

    "What was the percentage change in investment income (loss) net from 2007 to 2008?"

Although the question wording mentions "percentage change", according to the
validated "correct answer" (-512) we know that what is actually expected is the
**difference** in absolute dollar amount (in millions) between the years 2008
and 2007 (i.e., 89 – 601 = –512).  
Therefore the only figures that have to reside in the database are the
Investment Income (Loss) ‑ Net numbers for 2007 and 2008 (we also store 2006 for
completeness / realism).

The database schema is intentionally simple:

    Table: investment_income_loss_net
        year                INTEGER PRIMARY KEY
        amount_millions     REAL  -- value from the 10-K table (in millions)

Running the script will create (or overwrite) the SQLite file specified by the
`--output` argument (default: synthetic_finance.db).
"""

def build_db(path: str):
    # Remove existing DB to guarantee idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE investment_income_loss_net (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert rows (values in millions as shown in the original table)
    data = [
        (2006, 990),   # $ 990 million in 2006
        (2007, 601),   # $ 601 million in 2007
        (2008, 89),    # $  89 million in 2008
    ]
    cur.executemany(
        "INSERT INTO investment_income_loss_net (year, amount_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (will be overwritten).",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
