import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Helper functions
###############################################################################

def fresh_connection(db_path: str) -> sqlite3.Connection:
    """Open a brand-new SQLite file, overwriting any pre-existing copy."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def execute_batch(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


###############################################################################
# Schema & data population
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table describing each authorised stock-repurchase programme
    cur.execute(
        """
        CREATE TABLE repurchase_programs (
            program_id INTEGER PRIMARY KEY,
            program_name TEXT NOT NULL,
            authorised_amount REAL,
            start_year INTEGER
        )
        """
    )

    # Detailed line-items for repurchase transactions.  Multiple rows may exist
    # for a single year so that an agent must aggregate before calculating
    # averages.
    cur.execute(
        """
        CREATE TABLE repurchase_transactions (
            txn_id INTEGER PRIMARY KEY,
            program_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            shares_repur INTEGER NOT NULL,
            aggregate_cost REAL NOT NULL,
            repurchase_type TEXT,
            FOREIGN KEY(program_id) REFERENCES repurchase_programs(program_id)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # ─────────────────────────────────────────────────────────────────────────
    # Insert program metadata (some is intentionally irrelevant noise)
    # ─────────────────────────────────────────────────────────────────────────
    programs = [
        (1, "Prior Stock Repurchase Program", 300_000.0, 2005),
        (2, "New Stock Repurchase Program", 500_000.0, 2007),
        (3, "Strategic Buyback 2010", 250_000.0, 2010),  # distractor
    ]
    execute_batch(
        conn,
        "INSERT INTO repurchase_programs VALUES (?, ?, ?, ?)",
        programs,
    )

    # ─────────────────────────────────────────────────────────────────────────
    # Populate granular transaction rows.  Values are crafted so that when the
    # agent *aggregates* shares & cost per fiscal year, it will recover the
    # canonical averages found in the narrative (37.59 for 2005/2006 and
    # 34.27 for 2007).
    # ─────────────────────────────────────────────────────────────────────────
    txns = [
        # Fiscal 2005 – two separate open-market blocks
        (1, 1, 2005, 1300, 48_867.0, "open market"),
        (2, 1, 2005, 1300, 48_867.0, "open market"),

        # Fiscal 2006 – two blocks at identical price 37.59
        (3, 1, 2006, 1200, 45_108.0, "open market"),
        (4, 1, 2006, 1317, 49_572.03, "open market"),

        # Fiscal 2007 – split into two tranches under the new programme
        (5, 2, 2007, 6000, 205_620.0, "open market"),
        (6, 2, 2007, 2341, 80_249.0, "open market"),

        # Fiscal 2008 – irrelevant noise rows to mislead naïve agents
        (7, 2, 2008, 5000, 170_000.0, "open market"),
        (8, 3, 2010, 7500, 260_000.0, "accelerated"),
    ]
    execute_batch(
        conn,
        "INSERT INTO repurchase_transactions VALUES (?, ?, ?, ?, ?, ?)",
        txns,
    )


###############################################################################
# Entrypoint
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database "
        "with richer structure and distractor data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (will be overwritten).",
    )
    args = parser.parse_args()

    conn = fresh_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
