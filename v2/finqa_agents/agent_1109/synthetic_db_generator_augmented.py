import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator – Augmented Version
================================================
The mission of this *augmented* generator is to transform the previously
minimal single-table design into a *realistic*, **multi-table** financial
reporting schema that still contains all data required to answer the target
question but forces an agent to perform additional reasoning/joins.

High-level Concept
------------------
1. **Dimensional separation** – line-items ("Loans held-for-sale", etc.) are
   stored exactly *once* in a master/lookup table.
2. **Statement separation** – different disclosure statements (income
   statement, cash-flow statement, the focal *non-recurring fair-value
   changes*, …) receive their own surrogate IDs.
3. **Fact table** – actual numerical amounts live in a many-to-many bridge
   table (year × statement × line-item).
4. **Noise / decoys** – multiple statements & years are inserted that hold
   *irrelevant* data, so the agent must explicitly filter on the correct
   statement.

Relational Schema
=================
TABLE: statements
    statement_id   INTEGER PRIMARY KEY
    name           TEXT UNIQUE NOT NULL

TABLE: line_items
    item_id        INTEGER PRIMARY KEY
    name           TEXT UNIQUE NOT NULL

TABLE: statement_amounts
    year           INTEGER NOT NULL
    statement_id   INTEGER NOT NULL     -- FK → statements.statement_id
    item_id        INTEGER NOT NULL     -- FK → line_items.item_id
    amount         REAL    NOT NULL     -- absolute USD millions
    is_recurring   INTEGER NOT NULL     -- 0 = non-recurring, 1 = recurring
    PRIMARY KEY (year, statement_id, item_id)

Note that the `is_recurring` flag is another distraction: the correct line
items live in **non-recurring** form only for the focal statement, but many
other statements deliberately flip this flag to true.
"""

# ──────────────────────────────────────────────────────────────────────────
# Synthetic *core* data that will be required by downstream logic
# ──────────────────────────────────────────────────────────────────────────
CORE_NONRECURRING_VALUES = [
    # year,  line_item_name,               amount (abs., in millions)
    (2009, "loans retained",                     3550),
    (2009, "loans held-for-sale",                389),
    (2009, "total loans",                        3939),
    (2009, "other assets",                       104),
    (2009, "accounts payable and other liabilities", 31),
    # 2008 (the *target* year)
    (2008, "loans retained",                     1159),
    (2008, "loans held-for-sale",                2728),
    (2008, "total loans",                        3897),
    (2008, "other assets",                       685),
    (2008, "accounts payable and other liabilities", 285),
    # 2007
    (2007, "loans retained",                     218),
    (2007, "loans held-for-sale",                502),
    (2007, "total loans",                        720),
    (2007, "other assets",                       161),
    (2007, "accounts payable and other liabilities", 2),
]

# ──────────────────────────────────────────────────────────────────────────
# Decoy / noise data – unrelated statements & line items
# ──────────────────────────────────────────────────────────────────────────
FAKE_STATEMENTS = [
    "income statement",
    "balance sheet",
    "cash flow statement",
]

FAKE_LINE_ITEMS = [
    "net interest income",
    "personnel expenses",
    "cash and cash equivalents",
    "total liabilities",
]

import random, itertools, math
random.seed(42)


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS statements (
            statement_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS line_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS statement_amounts (
            year         INTEGER NOT NULL,
            statement_id INTEGER NOT NULL,
            item_id      INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            is_recurring INTEGER NOT NULL CHECK (is_recurring IN (0,1)),
            PRIMARY KEY (year, statement_id, item_id),
            FOREIGN KEY (statement_id) REFERENCES statements(statement_id),
            FOREIGN KEY (item_id)      REFERENCES line_items(item_id)
        );
        """
    )
    conn.commit()


def _ensure_statement(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO statements(name) VALUES (?)", (name,))
    cur.execute("SELECT statement_id FROM statements WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _ensure_line_item(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO line_items(name) VALUES (?)", (name,))
    cur.execute("SELECT item_id FROM line_items WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) Insert *real* statement (the one we actually need later)
    nonrec_stmt_id = _ensure_statement(cur, "nonrecurring fair value changes")

    # 2) Insert the required line items and attach them to the above stmt
    for year, item_name, amount in CORE_NONRECURRING_VALUES:
        item_id = _ensure_line_item(cur, item_name)
        cur.execute(
            """
            INSERT OR REPLACE INTO statement_amounts
            (year, statement_id, item_id, amount, is_recurring)
            VALUES (?, ?, ?, ?, 0);
            """,
            (year, nonrec_stmt_id, item_id, amount),
        )

    # 3) Populate *decoy* statements & line items with random numbers
    for fake_stmt in FAKE_STATEMENTS:
        stmt_id = _ensure_statement(cur, fake_stmt)

        # a) attach *real* line items with meaningless recurring data
        for (year, real_item_name, _) in CORE_NONRECURRING_VALUES:
            item_id = _ensure_line_item(cur, real_item_name)
            fake_amount = random.randint(50, 5000)
            cur.execute(
                "INSERT OR IGNORE INTO statement_amounts"
                " (year, statement_id, item_id, amount, is_recurring)"
                " VALUES (?, ?, ?, ?, 1)",
                (year, stmt_id, item_id, fake_amount),
            )

        # b) attach completely fake line items
        for fake_item in FAKE_LINE_ITEMS:
            item_id = _ensure_line_item(cur, fake_item)
            for year in {2007, 2008, 2009}:
                fake_amount = random.randint(10, 10000)
                cur.execute(
                    "INSERT OR IGNORE INTO statement_amounts"
                    " (year, statement_id, item_id, amount, is_recurring)"
                    " VALUES (?, ?, ?, ?, 1)",
                    (year, stmt_id, item_id, fake_amount),
                )

    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove any pre-existing DB for idempotency

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Augmented synthetic database created at '{db_path}'.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
