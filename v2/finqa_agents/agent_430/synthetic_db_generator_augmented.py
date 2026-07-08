import argparse
import sqlite3
from pathlib import Path

"""Synthetic *augmented* database generator

The original (non-augmented) generator created a single table with (year, metric,
value).  To increase reasoning complexity we now model a miniature financial
reporting schema with several inter-related tables:

1. statements
   One row per (year, statement_type).  A GAAP *and* a Non-GAAP statement is
   stored for each year so that an agent must first decide which statement is
   required for the task.

2. statement_items
   Individual line-items that belong to a particular statement.  The relevant
   figures for the task (Operating Income and Income Tax Expense for the GAAP
   2016 statement) are stored here.  Net Income is *omitted* for the 2016 GAAP
   statement but is present for the 2016 Non-GAAP statement (with a different
   value) to act as a decoy.

3. segment_operating_income
   Operating-income figures for two fictional business segments.  These rows are
   irrelevant for the queried net income but add noise.

The answer (3280) can still be derived by:
   statements  –> locate GAAP 2016 statement_id
   statement_items –> fetch Operating Income & Income Tax Expense for that id
   compute Net Income = Operating Income – Income Tax Expense
The extra tables/rows create alternative (incorrect) paths an agent could take.
"""

# ---------------------------------------------------------------------------
# Populate rows
# ---------------------------------------------------------------------------
STATEMENT_ROWS = [
    # (statement_id, year, statement_type, currency)
    (1, 2016, "GAAP", "USD"),
    (2, 2016, "NonGAAP", "USD"),
    (3, 2015, "GAAP", "USD"),
    (4, 2015, "NonGAAP", "USD"),
    (5, 2014, "GAAP", "USD"),
    (6, 2014, "NonGAAP", "USD"),
]

ITEM_ROWS = [
    # (item_id, statement_id, item_code,                 item_name,               value)
    # --- 2016 GAAP (statement_id = 1) ------------------------------------------------
    (1, 1, "OPER_INC",              "Operating Income",          4570.0),
    (2, 1, "TAX_EXP",               "Income Tax Expense",        1290.0),
    (3, 1, "EFF_TAX",               "Effective Tax Rate %",        28.9),
    # *No* NET_INC row here on purpose – must compute it.

    # --- 2016 Non-GAAP (statement_id = 2) -------------------------------------------
    (4, 2, "OPER_INC",              "Operating Income",          4674.0),
    (5, 2, "TAX_EXP",               "Income Tax Expense",        1352.0),
    (6, 2, "NET_INC",               "Net Income",                3322.0),  # decoy

    # --- 2015 GAAP (statement_id = 3) -----------------------------------------------
    (7, 3, "OPER_INC",              "Operating Income",          4664.0),
    (8, 3, "TAX_EXP",               "Income Tax Expense",        1250.0),
    (9, 3, "NET_INC",               "Net Income",                3414.0),

    # --- 2014 GAAP (statement_id = 5) -----------------------------------------------
    (10, 5, "OPER_INC",             "Operating Income",          4474.0),
    (11, 5, "TAX_EXP",              "Income Tax Expense",        1131.0),
    (12, 5, "NET_INC",              "Net Income",                3343.0),
]

SEGMENT_ROWS = [
    # (row_id, year, segment_name, operating_income)
    (1, 2016, "Segment_A", 730.0),
    (2, 2016, "Segment_B", 1050.0),
    (3, 2015, "Segment_A", 690.0),
]


# ---------------------------------------------------------------------------
# SQL helpers
# ---------------------------------------------------------------------------
CREATE_STATEMENTS_SQL = """
CREATE TABLE IF NOT EXISTS statements (
    id          INTEGER PRIMARY KEY,
    year        INTEGER NOT NULL,
    statement_type TEXT NOT NULL,   -- e.g., 'GAAP', 'NonGAAP'
    currency    TEXT NOT NULL
);
"""

CREATE_ITEMS_SQL = """
CREATE TABLE IF NOT EXISTS statement_items (
    id          INTEGER PRIMARY KEY,
    statement_id INTEGER NOT NULL,
    item_code   TEXT NOT NULL,
    item_name   TEXT NOT NULL,
    value       REAL NOT NULL,
    FOREIGN KEY (statement_id) REFERENCES statements(id)
);
"""

CREATE_SEGMENT_SQL = """
CREATE TABLE IF NOT EXISTS segment_operating_income (
    id          INTEGER PRIMARY KEY,
    year        INTEGER NOT NULL,
    segment_name TEXT NOT NULL,
    operating_income REAL NOT NULL
);
"""


def build_db(path: str):
    """Create and populate the augmented synthetic database."""
    # Make sure parent directory exists.
    Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop old tables if they exist so the generator is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_operating_income;
        DROP TABLE IF EXISTS statement_items;
        DROP TABLE IF EXISTS statements;
        """
    )

    # Create new tables.
    cur.execute(CREATE_STATEMENTS_SQL)
    cur.execute(CREATE_ITEMS_SQL)
    cur.execute(CREATE_SEGMENT_SQL)

    # Insert rows.
    cur.executemany(
        "INSERT INTO statements (id, year, statement_type, currency) VALUES (?, ?, ?, ?)",
        STATEMENT_ROWS,
    )
    cur.executemany(
        "INSERT INTO statement_items (id, statement_id, item_code, item_name, value) VALUES (?, ?, ?, ?, ?)",
        ITEM_ROWS,
    )
    cur.executemany(
        "INSERT INTO segment_operating_income (id, year, segment_name, operating_income) VALUES (?, ?, ?, ?)",
        SEGMENT_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()