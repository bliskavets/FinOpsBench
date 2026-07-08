import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script generates a *richer* SQLite database than the one built by
`synthetic_db_generator.py`.  The goal is to increase the number of
possible "paths" an agent might need to explore in order to retrieve the
numbers required to answer the question:

    "What is the percentage change in cash flow from operating activities
     from 2006 to 2007?"

Key design decisions for the augmented DB:

1.  A small schema-graph is introduced so that information is no longer
    accessible via a single table lookup.  Instead, an agent (or the
    helper tools) must walk through two tables—a header table
    (`financial_statements`) and a detail table (`statement_line_items`).

2.  Multiple statement types and MANY *distracting* line-items are added
    for several years (2004-2009).  The correct information still exists
    but is now surrounded by plausible noise.

3.  Random filler data is inserted for non-essential line items in order
    to prevent simple pattern matching on constant values.

Even though the environment is more complex, the correct answer remains
reachable through the following conceptual path:

    year -> financial_statements.id  ->  statement_line_items.amount

Only **two** hops, but the extra noise and the two-table join make it a
little harder for naïve agents to stumble upon the solution.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Table containing one row per statement (e.g., Cash-Flow Statement)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            statement_type  TEXT    NOT NULL,   -- e.g. 'Cash-Flow Statement'
            audited         INTEGER NOT NULL DEFAULT 1  -- 1=True, 0=False
        );
        """
    )

    # Detail rows for the given statement
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statement_line_items (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id     INTEGER NOT NULL,
            line_item_name   TEXT    NOT NULL,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY (statement_id) REFERENCES financial_statements(id)
        );
        """
    )

    # Optional lookup table for valid line-item aliases (adds more noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_item_aliases (
            canonical_name TEXT NOT NULL,
            alias          TEXT NOT NULL,
            PRIMARY KEY(canonical_name, alias)
        );
        """
    )

    conn.commit()


def insert_aliases(conn: sqlite3.Connection):
    """Populate a few aliases for common line names (pure distraction)."""
    alias_pairs = [
        ("cash flows from operating activities", "net cash provided by operations"),
        ("cash flows from operating activities", "operating cash flow"),
        ("capital spending", "capital expenditures"),
        ("free cash flow", "fcf"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO line_item_aliases (canonical_name, alias) VALUES (?, ?);",
        alias_pairs,
    )
    conn.commit()


def random_amount(low: float, high: float) -> float:
    """Return a random float rounded to one decimal place."""
    return round(random.uniform(low, high), 1)


def insert_statement_with_noise(
    conn: sqlite3.Connection,
    year: int,
    operating_cash_flow: float,
):
    """Insert a Cash-Flow Statement for the given year.

    Besides the *true* operating cash-flow number, half-a-dozen random
    lines (noise) are inserted.
    """

    cur = conn.cursor()
    # 1) Insert statement header
    cur.execute(
        "INSERT INTO financial_statements (year, statement_type, audited) VALUES (?, 'Cash-Flow Statement', 1);",
        (year,),
    )
    statement_id = cur.lastrowid

    # 2) Insert the critical line item
    cur.execute(
        """
        INSERT INTO statement_line_items (statement_id, line_item_name, amount_millions)
        VALUES (?, 'cash flows from operating activities', ?);
        """,
        (statement_id, operating_cash_flow),
    )

    # 3) Insert distracting line items (capital spending, free cash flow, etc.)
    noise_lines = [
        ("capital spending", random_amount(-400, -200)),
        ("proceeds from asset sales", random_amount(20, 100)),
        ("incremental pension funding net of tax", random_amount(25, 35)),
        ("free cash flow", random_amount(150, 500)),
        ("changes in working capital", random_amount(-50, 50)),
        ("interest paid", random_amount(-300, -100)),
    ]

    cur.executemany(
        "INSERT INTO statement_line_items (statement_id, line_item_name, amount_millions) VALUES (?, ?, ?);",
        [(statement_id, name, amt) for name, amt in noise_lines],
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the DB with data from 2004-2009, using real numbers for
    2006 and 2007 where needed and random numbers elsewhere.
    """
    # Real values (in millions) needed for the answer
    real_values = {
        2006: 401.4,
        2007: 673.0,
    }

    # Years to insert (add extra years for noise)
    years = [2004, 2005, 2006, 2007, 2008, 2009]

    for year in years:
        if year in real_values:
            ocf = real_values[year]
        else:
            # Generate a plausible but irrelevant operating CF value
            ocf = random_amount(300, 800)
        insert_statement_with_noise(conn, year, ocf)


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic financial SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB to create/overwrite.")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create database from scratch
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_aliases(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
