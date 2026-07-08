import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple

"""
This augmented database generator builds on top of the minimal version created
in `synthetic_db_generator.py`.  The goal is to introduce a richer schema and a
significantly larger amount of (mostly irrelevant) data so that an agent has to
perform more hops and reasoning steps to ultimately obtain the single number
needed for the task.

Schema overview
---------------
1. accounts
   id          INTEGER  primary-key autoincrement
   name        TEXT     official account name (unique)
   account_type TEXT    e.g. "asset", "contra_asset", "liability", etc.

2. account_aliases     -- provides extra noise / indirection
   id          INTEGER  primary-key autoincrement
   account_id  INTEGER  FK → accounts.id
   alias       TEXT     alternative spelling / shorthand for the account name

3. balances             -- period-end balances by fiscal-year
   id           INTEGER primary-key autoincrement
   account_id   INTEGER FK → accounts.id
   fiscal_year  INTEGER
   amount       INTEGER  stored in *thousands* exactly as in the source note.
"""


# ----------------------------------------------------------------------------
#                           SCHEMA CREATION
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table of GL accounts
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            account_type TEXT NOT NULL
        )
        """
    )

    # Optional aliases that can distract the agent
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS account_aliases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            alias TEXT NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
        """
    )

    # Year-end balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
        """
    )
    conn.commit()


# ----------------------------------------------------------------------------
#                           DATA POPULATION
# ----------------------------------------------------------------------------

ASSET_ACCOUNTS: List[Tuple[str, str]] = [
    ("Towers", "asset"),
    ("Equipment", "asset"),
    ("Buildings and Improvements", "asset"),
    ("Land and Improvements", "asset"),
    ("Construction in Progress", "asset"),
    ("Goodwill", "asset"),
]

CONTRA_ACCOUNTS: List[Tuple[str, str]] = [
    ("Accumulated Depreciation and Amortization", "contra_asset"),
    ("Accumulated Depletion", "contra_asset"),
]

LIABILITY_ACCOUNTS: List[Tuple[str, str]] = [
    ("Long-Term Debt", "liability"),
    ("Accounts Payable", "liability"),
]

ALL_ACCOUNTS: List[Tuple[str, str]] = ASSET_ACCOUNTS + CONTRA_ACCOUNTS + LIABILITY_ACCOUNTS


def insert_accounts(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert rows into `accounts` and return a mapping of account name → id."""
    cur = conn.cursor()
    id_map: Dict[str, int] = {}
    for name, acc_type in ALL_ACCOUNTS:
        cur.execute(
            "INSERT OR IGNORE INTO accounts (name, account_type) VALUES (?, ?)",
            (name, acc_type),
        )
        conn.commit()
        # Retrieve the id (works even if row pre-existed)
        cur.execute("SELECT id FROM accounts WHERE name = ?", (name,))
        acc_id = cur.fetchone()[0]
        id_map[name] = acc_id
    return id_map


def insert_aliases(conn: sqlite3.Connection, id_map: Dict[str, int]):
    """Add some aliases to create indirection/noise."""
    cur = conn.cursor()
    aliases = [
        ("Towers", ["Cell Towers", "Tower PP&E"]),
        ("Equipment", ["Network Equipment", "RF Gear"]),
        (
            "Accumulated Depreciation and Amortization",
            [
                "Acc. Depr & Amort.",
                "Accum. D&A",  # intentionally shortened
                "Depreciation Reserve",
            ],
        ),
    ]
    for canonical, alias_list in aliases:
        acc_id = id_map[canonical]
        for alias in alias_list:
            cur.execute(
                "INSERT OR IGNORE INTO account_aliases (account_id, alias) VALUES (?, ?)",
                (acc_id, alias),
            )
    conn.commit()


# The core numbers taken from the original task (all amounts are in thousands)
CORE_BALANCES = {
    "Accumulated Depreciation and Amortization": {
        2004: -996_973,
        2005: -1_279_049,
    }
}


def generate_random_balance(account_type: str) -> int:
    """Return a pseudo-random number appropriate for the account_type."""
    if account_type == "asset":
        return random.randint(20_000, 4_500_000)
    if account_type == "contra_asset":
        # Negative values, smaller magnitudes
        return -random.randint(100_000, 1_500_000)
    if account_type == "liability":
        return random.randint(50_000, 3_000_000)
    # Fallback
    return random.randint(10_000, 1_000_000)


YEARS: List[int] = [2003, 2004, 2005, 2006, 2007]


def insert_balances(conn: sqlite3.Connection, id_map: Dict[str, int]):
    cur = conn.cursor()
    random.seed(42)  # ensure reproducibility

    for account_name, acc_id in id_map.items():
        # Pull account_type for magnitude selection
        cur.execute("SELECT account_type FROM accounts WHERE id = ?", (acc_id,))
        acc_type = cur.fetchone()[0]
        for yr in YEARS:
            # Use core values if we have them; otherwise generate noise
            if account_name in CORE_BALANCES and yr in CORE_BALANCES[account_name]:
                amount = CORE_BALANCES[account_name][yr]
            else:
                amount = generate_random_balance(acc_type)
            cur.execute(
                "INSERT INTO balances (account_id, fiscal_year, amount) VALUES (?, ?, ?)",
                (acc_id, yr, amount),
            )
    conn.commit()


# ----------------------------------------------------------------------------
#                         DATABASE CONSTRUCTION ENTRY
# ----------------------------------------------------------------------------

def generate_database(path: str):
    # Ensure idempotency
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        id_map = insert_accounts(conn)
        insert_aliases(conn, id_map)
        insert_balances(conn, id_map)
    finally:
        conn.close()


# ----------------------------------------------------------------------------
#                                 CLI
# ----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Augmented synthetic finance DB generator (more complex schema)"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be stored",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
