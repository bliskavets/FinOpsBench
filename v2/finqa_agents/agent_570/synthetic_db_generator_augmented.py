import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
This augmented DB generator intentionally makes the data model richer (and therefore
reasoning harder) than the minimal version used earlier.  
The schema mimics a small portion of an ERP system:

1. companies                — master list of companies in the synthetic universe
2. financial_statements     — one row per (company, year, statement_type)
3. line_items               — granular line-item values (amounts in *millions*)

Only a subset of those rows is actually required to answer the target question, but
many additional, irrelevant rows are added to introduce noise and potential traps for
an agent.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def execute_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()

# ---------------------------------------------------------------------------
# Schema definition
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS financial_statements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id      INTEGER NOT NULL,
    year            INTEGER NOT NULL,
    statement_type  TEXT NOT NULL CHECK(statement_type IN ('Income Statement', 'Balance Sheet', 'Cash Flow')),
    FOREIGN KEY (company_id) REFERENCES companies(id)
);

CREATE TABLE IF NOT EXISTS line_items (
    statement_id        INTEGER NOT NULL,
    line_item_name      TEXT NOT NULL,
    amount_millions     INTEGER NOT NULL,
    PRIMARY KEY (statement_id, line_item_name),
    FOREIGN KEY (statement_id) REFERENCES financial_statements(id)
);
"""

# ---------------------------------------------------------------------------
# Core data to satisfy the question (ground-truth rows)
# ---------------------------------------------------------------------------

def insert_ground_truth_rows(cur: sqlite3.Cursor):
    """Insert the rows that are strictly required to answer the question."""
    # 1. Create company record for Entergy Corporation.
    cur.execute("INSERT INTO companies(name) VALUES (?)", ("Entergy Corporation",))
    entergy_id = cur.lastrowid

    # 2. Add income statement for 2009 & 2010.
    stmt_rows: List[Tuple[int, int, str]] = [
        (entergy_id, 2009, "Income Statement"),
        (entergy_id, 2010, "Income Statement"),
    ]
    cur.executemany(
        "INSERT INTO financial_statements(company_id, year, statement_type) VALUES (?, ?, ?)",
        stmt_rows,
    )

    # Map years -> statement_id just created.
    cur.execute(
        "SELECT id, year FROM financial_statements WHERE company_id = ? AND statement_type = 'Income Statement'",
        (entergy_id,),
    )
    id_map = {year: stmt_id for stmt_id, year in cur.fetchall()}

    # 3. Insert relevant line items for those two statements.
    line_items = [
        # 2009 line items
        (id_map[2009], "Net revenue", 4694),
        (id_map[2009], "Operating income", 820),
        (id_map[2009], "Total expenses", 3874),
        # 2010 line items
        (id_map[2010], "Net revenue", 5051),
        (id_map[2010], "Operating income", 900),
        (id_map[2010], "Total expenses", 4151),
    ]
    cur.executemany(
        "INSERT INTO line_items(statement_id, line_item_name, amount_millions) VALUES (?, ?, ?)",
        line_items,
    )

# ---------------------------------------------------------------------------
# Noise / distraction data generators
# ---------------------------------------------------------------------------

COMPANY_NAMES = [
    "Contoso Energy",
    "Globex Corporation",
    "Initech Limited",
    "Soylent Industries",
    "Umbrella Holdings",
]

LINE_ITEM_NAMES_IS = [
    "Net revenue",
    "Operating income",
    "Gross profit",
    "Research & development",
    "Selling, general & admin",
    "Total expenses",
]


def add_noise_rows(cur: sqlite3.Cursor, random_seed: int = 42):
    random.seed(random_seed)

    # 1. Add extra companies.
    company_ids = {}
    for name in COMPANY_NAMES:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (name,))
        company_ids[name] = cur.lastrowid

    # 2. For each company generate income statements for multiple years with random figures.
    for name, comp_id in company_ids.items():
        years = random.sample(range(2005, 2021), 5)  # 5 random years per company
        for yr in years:
            cur.execute(
                "INSERT INTO financial_statements(company_id, year, statement_type) VALUES (?, ?, 'Income Statement')",
                (comp_id, yr),
            )
            stmt_id = cur.lastrowid
            # Fill 4–6 random line items
            for li_name in random.sample(LINE_ITEM_NAMES_IS, random.randint(4, 6)):
                amount = random.randint(100, 9000)  # bogus amount in millions
                cur.execute(
                    "INSERT INTO line_items(statement_id, line_item_name, amount_millions) VALUES (?, ?, ?)",
                    (stmt_id, li_name, amount),
                )

# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    execute_script(conn, SCHEMA_SQL)
    cur = conn.cursor()

    # Insert ground-truth rows first so we know they exist.
    insert_ground_truth_rows(cur)

    # Add a bunch of noisy, irrelevant data.
    add_noise_rows(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
