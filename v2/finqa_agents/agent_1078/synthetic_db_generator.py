import argparse
import sqlite3
from pathlib import Path

"""
This script builds a **minimal** synthetic SQLite database that contains exactly
those facts required to answer the sample question:
    "what percentage of commercial paper outstanding as of december 31 , 2010 was for bank subsidiaries?"

Schema (very compact on purpose):
---------------------------------------------------
commercial_paper_outstanding
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    report_date      TEXT      -- YYYY-MM-DD
    entity_category  TEXT      -- e.g. 'bank', 'non-bank', 'total_citigroup'
    amount_billion   REAL      -- numeric figure in billions of dollars
---------------------------------------------------

Only three rows are inserted for the reporting date 2010-12-31.
"""


def build_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (will create file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotent build)
    cur.execute("DROP TABLE IF EXISTS commercial_paper_outstanding")

    # Create table
    cur.execute(
        """
        CREATE TABLE commercial_paper_outstanding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            entity_category TEXT NOT NULL,
            amount_billion REAL NOT NULL
        )
        """
    )

    # Insert the three critical rows
    data_rows = [
        ("2010-12-31", "non-bank", 9.7),
        ("2010-12-31", "bank", 15.0),
        ("2010-12-31", "total_citigroup", 24.7),
    ]
    cur.executemany(
        "INSERT INTO commercial_paper_outstanding (report_date, entity_category, amount_billion)\n         VALUES (?, ?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Citi liquidity scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
