import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (basic version)
-------------------------------------------
This script creates a minimal SQLite database containing exactly the data
needed to answer the question:
    "What percentage of the net proceeds came from the floating rates due in
    2015 and 2016?"

Schema (very small):
    notes_summary(
        id INTEGER PRIMARY KEY,
        description TEXT NOT NULL,
        amount REAL NOT NULL   -- stored in millions USD
    )

Rows inserted replicate the key lines from the markdown table inside the
scenario so that downstream tools can query them.

Usage example:
    python synthetic_db_generator.py --output synthetic_finance.db
"""

def build_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Drop table if exists (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS notes_summary;")

    # 2. Create table
    cur.execute(
        """
        CREATE TABLE notes_summary (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount      REAL NOT NULL
        );
        """
    )

    # 3. Insert rows corresponding to the markdown table (amounts in millions)
    rows = [
        ("floating rate due december 15 2015", 500.0),
        ("floating rate due december 15 2016", 350.0),
        ("1.20% note due december 15 2016", 650.0),
        ("2.25% note due december 15 2018", 750.0),
        ("discount and issuance costs", -2.0),
        ("net proceeds", 2248.0)
    ]

    cur.executemany(
        "INSERT INTO notes_summary (description, amount) VALUES (?, ?);",
        rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created."
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()