import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice
from datetime import date, timedelta

"""
This script creates a richer / noisier sqlite database than the minimal version.
The financial figures relevant for the question (Juniperus & JCHL 2008-12-31)
remain identical, but they are now hidden inside a multi-table schema together
with dozens of extra, distracting rows.
"""

DB_DEFAULT = "synthetic_finance.db"

# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------

def random_date(year: int) -> str:
    """Return a random ISO date inside *year*."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    delta = end - start
    return str(start + timedelta(days=randint(0, delta.days)))


def create_schema(cur: sqlite3.Cursor):
    # master data for legal entities
    cur.execute(
        """
        CREATE TABLE entities (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            legal_name      TEXT NOT NULL UNIQUE,
            country         TEXT,
            sector          TEXT
        );
        """
    )

    # a statement header table (one row per period / entity)
    cur.execute(
        """
        CREATE TABLE financial_statements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id       INTEGER NOT NULL,
            statement_date  TEXT    NOT NULL,    -- ISO
            audited         INTEGER DEFAULT 1,   -- bool 0/1
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );
        """
    )

    # line items – a statement can have many line-items
    cur.execute(
        """
        CREATE TABLE line_items (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id      INTEGER NOT NULL,
            item_name         TEXT    NOT NULL,
            amount_million    REAL    NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES financial_statements(id)
        );
        """
    )

    # some unrelated table to add noise
    cur.execute(
        """
        CREATE TABLE forex_rates (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            fx_date TEXT NOT NULL,
            ccy     TEXT NOT NULL,
            rate    REAL NOT NULL
        );
        """
    )


def insert_entities(cur: sqlite3.Cursor):
    # Question-relevant entities first
    entities = [
        ("Juniperus", "BM", "Reinsurance"),
        ("JCHL", "BM", "Holding")
    ]

    # Add a handful of distractors
    distractors = [
        ("Globex", "US", "Conglomerate"),
        ("Initech", "US", "Technology"),
        ("Hooli", "US", "Technology"),
        ("Vehement Capital Partners", "KY", "Hedge Fund"),
    ]
    entities.extend(distractors)

    cur.executemany(
        "INSERT INTO entities (legal_name, country, sector) VALUES (?, ?, ?);",
        entities,
    )


def get_entity_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM entities WHERE legal_name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Entity '{name}' not found while generating DB")
    return row[0]


def insert_statement_with_items(cur: sqlite3.Cursor, entity_id: int, as_of: str,
                                assets: float, liabilities: float):
    cur.execute(
        "INSERT INTO financial_statements (entity_id, statement_date) VALUES (?, ?);",
        (entity_id, as_of),
    )
    statement_id = cur.lastrowid

    # Insert the two relevant items plus a couple of irrelevant ones.
    item_rows = [
        (statement_id, "Total Assets", assets),
        (statement_id, "Total Liabilities", liabilities),
        (statement_id, "Shareholders' Equity", round(max(assets - liabilities, 1.0), 2)),
        (statement_id, "Net Premiums", round(uniform(5.0, 25.0), 2)),
    ]
    cur.executemany(
        "INSERT INTO line_items (statement_id, item_name, amount_million) VALUES (?, ?, ?);",
        item_rows,
    )


def populate_financials(cur: sqlite3.Cursor):
    # ***** Question-critical data *****
    juniperus_id = get_entity_id(cur, "Juniperus")
    jchl_id = get_entity_id(cur, "JCHL")

    insert_statement_with_items(cur, juniperus_id, "2008-12-31", 70.0, 12.0)  # 70 A / 12 L
    insert_statement_with_items(cur, jchl_id,      "2008-12-31", 51.0, 10.0)  # 51 A / 10 L

    # ***** Additional noisy financials *****
    years = [2007, 2008, 2009, 2010, 2011]
    all_entities = ["Juniperus", "JCHL", "Globex", "Initech", "Hooli", "Vehement Capital Partners"]

    for ent in all_entities:
        ent_id = get_entity_id(cur, ent)
        for yr in years:
            # Skip the already inserted critical rows (Juniperus & JCHL 2008-12-31)
            if ent in ("Juniperus", "JCHL") and yr == 2008:
                continue
            assets = round(uniform(40.0, 200.0), 2)  # random numbers, not relevant
            liabilities = round(assets * uniform(0.1, 0.9), 2)
            insert_statement_with_items(cur, ent_id, random_date(yr), assets, liabilities)

    # extra noise in fx table
    ccys = ["USD", "EUR", "GBP", "JPY"]
    for d in range(365):
        cur.execute(
            "INSERT INTO forex_rates (fx_date, ccy, rate) VALUES (?, ?, ?);",
            (str(date(2008, 1, 1) + timedelta(days=d)), choice(ccys), round(uniform(0.5, 1.5), 4)),
        )


# --------------------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT,
                        help="SQLite file that will be (re)created")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(exist_ok=True, parents=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    try:
        create_schema(cur)
        insert_entities(cur)
        populate_financials(cur)
        conn.commit()
        print(f"Augmented DB created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()