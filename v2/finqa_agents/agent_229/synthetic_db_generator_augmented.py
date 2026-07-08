#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Creates an augmented (more complex) SQLite database which still contains
all the information necessary to compute the percentage change in the
allowance for uncollectible accounts from year-end 2003 to 2004 but hides
it behind a richer, more realistic-looking schema.

Schema (augmented version)
--------------------------
financial_statements
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    year            INTEGER              -- e.g. 2004
    statement_type  TEXT                 -- e.g. "Balance Sheet",
                                           "Income Statement", etc.

statement_line_items
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    fs_id           INTEGER              -- FK -> financial_statements.id
    line_item       TEXT                 -- e.g. "Allowance – Uncollectible (EOY)"
    amount_usd      REAL                 -- numeric value in USD millions

    FOREIGN KEY(fs_id) REFERENCES financial_statements(id)

The data population logic deliberately inserts a variety of *irrelevant*
rows (other years, other statement types, other line items) so that an
agent must pick the correct rows and perform at least two joins / filter
operations to extract the required numbers.

Run as:
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""
import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Core synthetic values we actually need
# ---------------------------------------------------------------------------
# year : allowance end-of-year
ALLOWANCE_DATA = {
    2003: 607.0,
    2004: 462.0,
    2005: 343.0,
}

# Some additional fake line items to act as distractors
OTHER_BALANCE_SHEET_ITEMS = [
    ("Cash and Cash Equivalents", [1250.0, 1110.0, 940.0]),  # 2003-2005
    ("Total Assets",             [8420.0, 9150.0, 10110.0]),
    ("Total Liabilities",        [5100.0, 5480.0, 5990.0]),
]

INCOME_STATEMENT_ITEMS = [
    ("Revenue",                  [3720.0, 4100.0, 4680.0]),
    ("Net Income",               [210.0,  245.0,  320.0]),
]

YEARS = [2003, 2004, 2005]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create the SQLite DB and populate it with the augmented synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean slate (idempotent script)
    cur.executescript(
        """
        DROP TABLE IF EXISTS statement_line_items;
        DROP TABLE IF EXISTS financial_statements;
        """
    )

    # ---------------------------------------------------------------------
    # Schema creation
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            statement_type TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE statement_line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fs_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            FOREIGN KEY(fs_id) REFERENCES financial_statements(id)
        )
        """
    )

    # ---------------------------------------------------------------------
    # Populate financial_statements rows for each year and statement type
    # ---------------------------------------------------------------------
    fs_rows = []
    for year in YEARS:
        for st_type in ("Balance Sheet", "Income Statement"):
            fs_rows.append((year, st_type))
    cur.executemany(
        "INSERT INTO financial_statements (year, statement_type) VALUES (?, ?)",
        fs_rows,
    )

    # Fetch the generated primary keys so we can use them later
    cur.execute("SELECT id, year, statement_type FROM financial_statements")
    fs_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}  # (year, type) -> id

    # ---------------------------------------------------------------------
    # Insert the *real* allowance items we care about (under Balance Sheet)
    # ---------------------------------------------------------------------
    allowance_rows = []
    for year, amount in ALLOWANCE_DATA.items():
        fs_id = fs_map[(year, "Balance Sheet")]
        allowance_rows.append((fs_id, "Allowance – Uncollectible (EOY)", amount))
    cur.executemany(
        "INSERT INTO statement_line_items (fs_id, line_item, amount_usd) VALUES (?, ?, ?)",
        allowance_rows,
    )

    # ---------------------------------------------------------------------
    # Insert additional (distractor) balance-sheet items
    # ---------------------------------------------------------------------
    distractor_rows = []
    for line_item_name, amounts in OTHER_BALANCE_SHEET_ITEMS:
        for year, amount in zip(YEARS, amounts):
            fs_id = fs_map[(year, "Balance Sheet")]
            distractor_rows.append((fs_id, line_item_name, amount))
    cur.executemany(
        "INSERT INTO statement_line_items (fs_id, line_item, amount_usd) VALUES (?, ?, ?)",
        distractor_rows,
    )

    # ---------------------------------------------------------------------
    # Insert income-statement items (more noise)
    # ---------------------------------------------------------------------
    income_rows = []
    for line_item_name, amounts in INCOME_STATEMENT_ITEMS:
        for year, amount in zip(YEARS, amounts):
            fs_id = fs_map[(year, "Income Statement")]
            income_rows.append((fs_id, line_item_name, amount))
    cur.executemany(
        "INSERT INTO statement_line_items (fs_id, line_item, amount_usd) VALUES (?, ?, ?)",
        income_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
