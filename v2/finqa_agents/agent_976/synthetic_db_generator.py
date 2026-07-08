#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the information necessary to
answer the question

    "what are the total current liabilities for 2013?"

Current liabilities, for the purpose of the question, are defined as the sum of

    • short-term borrowings
    • current portion of long-term debt

for the fiscal year 2013.

A single table, `balance_sheet_items`, is sufficient:

    balance_sheet_items(
        item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name   TEXT,    -- e.g. "short-term borrowings"
        fiscal_year INTEGER, -- e.g. 2013
        value       REAL     -- stored in millions
    )

Rows are inserted for 2013 and, for completeness (not required for the answer),
for 2012.

The script accepts:
    --output  path/to/synthetic_finance.db  (default provided by runner)

Running it will create / overwrite the database at the given path.
"""

import argparse
import sqlite3
from pathlib import Path

# --- Synthetic data to be inserted ------------------------------------------------
DATA_ROWS = [
    # item_name, fiscal_year, value (millions)
    ("cash cash equivalents and marketable securities", 2013, 1642.1),
    ("short-term borrowings",                      2013, 179.1),
    ("current portion of long-term debt",         2013, 353.6),
    ("long-term debt",                            2013, 1129.8),
    ("total debt",                                2013, 1662.5),

    # 2012 figures – not strictly needed but included for realism
    ("cash cash equivalents and marketable securities", 2012, 2590.8),
    ("short-term borrowings",                      2012, 172.1),
    ("current portion of long-term debt",         2012, 216.6),
    ("long-term debt",                            2012, 2060.8),
    ("total debt",                                2012, 2449.5),
]

# ----------------------------------------------------------------------------------

def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    if db_path.exists():
        db_path.unlink()  # overwrite to guarantee deterministic contents

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE balance_sheet_items (
                item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name   TEXT NOT NULL,
                fiscal_year INTEGER NOT NULL,
                value       REAL NOT NULL
            );
            """
        )

        conn.executemany(
            "INSERT INTO balance_sheet_items (item_name, fiscal_year, value) VALUES (?, ?, ?);",
            DATA_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("synthetic_finance.db"))
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()