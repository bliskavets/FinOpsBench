import argparse
import sqlite3
from pathlib import Path
from typing import Optional

"""
synthetic_db_generator_augmented.py
===================================
This **augmented** database generator builds a substantially richer SQLite
schema than the minimal version created in `synthetic_db_generator.py`.  The
purpose of the added complexity is to force an agent to perform additional
reasoning hops (via high-level tools) while still keeping the ground-truth
answer intact and discoverable.

Schema Overview
---------------
1. brands
      id      INTEGER  PK
      name    TEXT     UNIQUE

2. transactions
      id      INTEGER  PK
      type    TEXT     -- e.g. "Divestiture", "Acquisition", etc.
      date    TEXT     -- ISO-8601 date string

3. transaction_amounts
      id              INTEGER PK
      transaction_id  INTEGER  FK → transactions(id)
      amount_type     TEXT     -- "proceeds", "gain", "consideration", etc.
      amount_mn       REAL     -- amount in millions of USD

4. divestitures
      id              INTEGER PK
      brand_id        INTEGER  FK → brands(id)
      transaction_id  INTEGER  FK → transactions(id)
      buyer           TEXT

5. acquisitions  (noise / distractor table)
      id              INTEGER PK
      brand_id        INTEGER  FK → brands(id)
      transaction_id  INTEGER  FK → transactions(id)
      seller          TEXT

Only *one* row buried in this denormalised structure is actually needed to
answer the target question:

   • Brand  : Starter (brand_id = 1)
   • Txn id : 1 (type = "Divestiture", 2007-12-17)
   • Amounts: proceeds = 60.0   gain = 28.6   (both in millions USD)

Several unrelated transactions, brands and amounts are inserted purely as
camouflage.
"""

###############################################################################
# Helper functions
###############################################################################

def _execute_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script with foreign keys turned on."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(script)
    conn.commit()

###############################################################################
# Database creation
###############################################################################

def create_augmented_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # always start fresh for reproducibility

    conn = sqlite3.connect(db_path)

    # ---------------------------------------------------------------------
    # 1. Core schema (see docstring above)
    # ---------------------------------------------------------------------
    _execute_script(
        conn,
        """
        CREATE TABLE brands (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE transactions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            type    TEXT NOT NULL,
            date    TEXT NOT NULL
        );

        CREATE TABLE transaction_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id  INTEGER NOT NULL REFERENCES transactions(id),
            amount_type     TEXT    NOT NULL,
            amount_mn       REAL    NOT NULL
        );

        CREATE TABLE divestitures (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_id        INTEGER NOT NULL REFERENCES brands(id),
            transaction_id  INTEGER NOT NULL REFERENCES transactions(id),
            buyer           TEXT
        );

        -- A distractor table that is *not* needed to answer the question
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_id        INTEGER NOT NULL REFERENCES brands(id),
            transaction_id  INTEGER NOT NULL REFERENCES transactions(id),
            seller          TEXT
        );
        """,
    )

    # ---------------------------------------------------------------------
    # 2. Populate reference data
    # ---------------------------------------------------------------------
    cur = conn.cursor()

    # Brands (id values will be 1, 2, 3, ... in insertion order)
    brands = [
        ("Starter",),           # id=1 – the one we care about
        ("Cole Haan",),         # distractor
        ("Umbro",),             # distractor
        ("Converse",),          # distractor (acquisition retained)
    ]
    cur.executemany("INSERT INTO brands(name) VALUES (?)", brands)

    # Transactions – include both divestitures and acquisitions to add noise
    transactions = [
        ("Divestiture", "2007-12-17"),   # id=1 – Starter sale
        ("Divestiture", "2012-11-16"),   # id=2 – Cole Haan sale (noise)
        ("Divestiture", "2012-10-25"),   # id=3 – Umbro sale (noise)
        ("Acquisition",  "2003-07-09"),  # id=4 – Converse acquisition (noise)
    ]
    cur.executemany("INSERT INTO transactions(type, date) VALUES (?,?)", transactions)

    # transaction_amounts: proceeds, gain and some unrelated amounts
    amounts = [
        # Starter divestiture (transaction_id=1)
        (1, "proceeds", 60.0),
        (1, "gain",      28.6),
        # Cole Haan (noise)
        (2, "proceeds", 570.0),
        (2, "gain",      89.0),
        # Umbro (noise)
        (3, "proceeds", 225.0),
        (3, "gain",       42.5),
        # Converse acquisition (noise – different amount types)
        (4, "consideration", 305.0),
    ]
    cur.executemany(
        "INSERT INTO transaction_amounts(transaction_id, amount_type, amount_mn) VALUES (?,?,?)",
        amounts,
    )

    # divestitures table rows – link brands ↔ transactions
    divestitures = [
        (1, 1, "Iconix Brand Group, Inc."),  # Starter
        (2, 2, "Apax Partners"),             # Cole Haan
        (3, 3, "IBIS Holdings"),             # Umbro (fictional buyer)
    ]
    cur.executemany(
        "INSERT INTO divestitures(brand_id, transaction_id, buyer) VALUES (?,?,?)",
        divestitures,
    )

    # acquisitions table row (purely distractive)
    cur.execute(
        "INSERT INTO acquisitions(brand_id, transaction_id, seller) VALUES (?,?,?)",
        (4, 4, "Bank of America"),
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with additional complexity.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)
    print(f"Augmented synthetic DB created at: {db_path}")


if __name__ == "__main__":
    main()
