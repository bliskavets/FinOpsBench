import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
A *fixed* version of the augmented synthetic-database generator.

Previous revision crashed because of an `ON CONFLICT` clause that
referred to a `(statement_id, item_name)` uniqueness constraint that did
not actually exist in the table definition.  We simply **removed the UPSERT**
logic – duplicates are impossible because noise never uses the two
required metric names – and keep the schema unchanged.  The rest of the
script is identical.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statements (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            type       TEXT    NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statement_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            item_name    TEXT    NOT NULL,
            amount       REAL    NOT NULL,
            unit         TEXT    NOT NULL CHECK (unit IN ('million', 'billion')),
            FOREIGN KEY (statement_id) REFERENCES statements(id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Insertion helpers
# ---------------------------------------------------------------------------

def insert_company(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def insert_statement(conn: sqlite3.Connection, company_id: int, year: int, st_type: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO statements (company_id, year, type) VALUES (?, ?, ?);",
        (company_id, year, st_type),
    )
    conn.commit()
    return cur.lastrowid


def insert_item(conn: sqlite3.Connection, statement_id: int, item: str, amount: float, unit: str):
    conn.execute(
        "INSERT INTO statement_items (statement_id, item_name, amount, unit) VALUES (?, ?, ?, ?);",
        (statement_id, item, amount, unit),
    )

# ---------------------------------------------------------------------------
# Noise helpers
# ---------------------------------------------------------------------------

NOISE_ITEMS = [
    "net_income",
    "total_revenue",
    "operating_expenses",
    "ebitda",
    "capital_expenditure",
    "debt_repayment",
]


def populate_noise_for_statement(conn: sqlite3.Connection, statement_id: int, rng: random.Random):
    noisy_units = ["million", "billion"]
    for _ in range(rng.randint(4, 8)):
        item = rng.choice(NOISE_ITEMS)
        amount = round(rng.uniform(50, 5000), 2)
        unit = rng.choice(noisy_units)
        insert_item(conn, statement_id, item, amount, unit)

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def populate_database(conn: sqlite3.Connection):
    rng = random.Random(42)

    # Companies
    acme_id = insert_company(conn, "ACME Rail Corp")
    beta_id = insert_company(conn, "Beta Airlines")
    gamma_id = insert_company(conn, "Gamma Logistics")

    years = [2008, 2009, 2010, 2011]
    types = ["cashflow", "balance_sheet"]

    # Noise + skeleton statements
    for cid in (acme_id, beta_id, gamma_id):
        for y in years:
            for st_type in types:
                st_id = insert_statement(conn, cid, y, st_type)
                populate_noise_for_statement(conn, st_id, rng)

    # ------------------------------------------------------------------
    # Insert the TWO critical rows required for the target question
    # ------------------------------------------------------------------
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM statements WHERE company_id = ? AND year = 2010 AND type = 'cashflow';",
        (acme_id,),
    )
    acme_2010_cf_id = cur.fetchone()[0]

    insert_item(conn, acme_2010_cf_id, "cash_generated_by_operating_activities", 4500.0, "million")
    insert_item(conn, acme_2010_cf_id, "free_cash_flow", 1400.0, "million")

    conn.commit()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database (fixed version)."
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_PATH,
        help="Destination path for the SQLite DB (defaults to synthetic_finance.db)",
    )
    args = parser.parse_args()

    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
