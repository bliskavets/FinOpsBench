import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a richer SQLite database than the minimal
version.  It introduces multiple tables, extra obligations, and per–period
break-downs so that an agent must perform additional hops to retrieve the
pieces of data required to answer the original question:
    "What percentage of total contractual cash obligations is operating leases?"

Schema (ER diagram style)
=========================
periods
    id          INTEGER  PK
    code        TEXT     UNIQUE  -- e.g. "TOTAL", "LT1Y", etc.
    description TEXT

obligations
    id          INTEGER  PK
    name        TEXT     UNIQUE  -- e.g. "operating leases"
    category    TEXT              -- e.g. "commitment", "financing"
    notes       TEXT

payments
    id          INTEGER  PK
    obligation_id INTEGER  FK -> obligations(id)
    period_id     INTEGER  FK -> periods(id)
    amount_mln    REAL           -- amount in millions (may be NULL)

The *only* numbers that are relevant to the correct answer are:
    operating leases (period TOTAL)        = 72.6
    total contractual cash obligations     = 951.5
All other rows/data are distractors.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # periods table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # obligations table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            category TEXT,
            notes    TEXT
        );
        """
    )

    # payments table (many-to-many between obligations and periods)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id INTEGER NOT NULL,
            period_id     INTEGER NOT NULL,
            amount_mln    REAL,
            FOREIGN KEY (obligation_id) REFERENCES obligations(id),
            FOREIGN KEY (period_id)     REFERENCES periods(id)
        );
        """
    )

    conn.commit()


def _seed_periods(conn: sqlite3.Connection) -> None:
    """Insert canonical period codes used in the disclosure table."""
    period_rows: List[Tuple[str, str]] = [
        ("LT1Y", "Less than 1 year"),
        ("1_3Y", "1-3 years"),
        ("4_5Y", "4-5 years"),
        ("GT5Y", "After 5 years"),
        ("TOTAL", "Aggregate total across all periods"),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO periods (code, description) VALUES (?, ?);",
        period_rows,
    )
    conn.commit()


def _get_period_id(conn: sqlite3.Connection, code: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM periods WHERE code = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Period code '{code}' not found.")
    return row[0]


def _insert_obligation(conn: sqlite3.Connection, name: str, category: str = None, notes: str = None) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO obligations (name, category, notes) VALUES (?, ?, ?);",
        (name, category, notes),
    )
    conn.commit()
    cur.execute("SELECT id FROM obligations WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _seed_core_obligations(conn: sqlite3.Connection) -> None:
    """Insert the obligations that appear in the real table."""
    # Mapping: obligation name -> total amount (in millions)
    core_totals = {
        "debt": 825.0,
        "operating leases": 72.6,
        "interest on debt": 30.8,
        "pension obligations": 6.1,
        "capital commitment obligations": 0.6,
        "purchase and other commitments": 16.4,
        "total contractual cash obligations": 951.5,
    }

    total_pid = _get_period_id(conn, "TOTAL")

    for name, total_amount in core_totals.items():
        oid = _insert_obligation(conn, name, category="commitment")
        conn.execute(
            "INSERT OR REPLACE INTO payments (obligation_id, period_id, amount_mln) VALUES (?, ?, ?);",
            (oid, total_pid, total_amount),
        )

    conn.commit()


###############################################################################
# Add *distractor* data to make the environment noisier                        #
###############################################################################

DISTRACTOR_OBLIGATIONS = [
    "derivative contracts",
    "environmental liabilities",
    "royalty agreements",
    "warranty provisions",
    "contingent acquisition payments",
]


def _seed_distractors(conn: sqlite3.Connection, seed: int = 42) -> None:
    random.seed(seed)
    period_codes = ["LT1Y", "1_3Y", "4_5Y", "GT5Y", "TOTAL"]

    for name in DISTRACTOR_OBLIGATIONS:
        oid = _insert_obligation(conn, name, category="distractor")
        for code in period_codes:
            pid = _get_period_id(conn, code)
            # Generate a random amount between 5 and 900 (to overlap scales)
            amount = round(random.uniform(5.0, 900.0), 1)
            # Skip a few random cells to create sparsity
            if random.random() < 0.15 and code != "TOTAL":
                amount = None  # NULL entry
            conn.execute(
                "INSERT OR REPLACE INTO payments (obligation_id, period_id, amount_mln) VALUES (?, ?, ?);",
                (oid, pid, amount),
            )

    conn.commit()


###############################################################################
# Main entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _seed_periods(conn)
        _seed_core_obligations(conn)
        _seed_distractors(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
