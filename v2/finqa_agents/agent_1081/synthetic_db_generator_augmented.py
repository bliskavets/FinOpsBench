import argparse
import sqlite3
import random

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# Builds a more elaborate version of the synthetic finance database initially
# created in step 2.  The goal of this augmented DB is to increase the level of
# indirection an autonomous agent must deal with while *still* keeping the
# necessary information to answer the target question accessible (albeit via a
# slightly longer reasoning chain).
# -----------------------------------------------------------------------------
# Schema (augmented):
#   accounts (account_id PK, account_name, category)
#   yearly_account_balances (id PK, account_id FK, year, balance_beginning, balance_end)
#   account_transactions (txn_id PK, account_id FK, year, amount, txn_type)
#   metadata (key PK, value)
#
# The critical data required for the answer lives in the row where
#   account_name == "Allowance for Doubtful Accounts" AND year IN (2016, 2017)
# inside yearly_account_balances.
# -----------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core account dimension table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            account_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            account_name TEXT    NOT NULL UNIQUE,
            category     TEXT
        );
        """
    )

    # Yearly balances fact table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_account_balances (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id        INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            balance_beginning REAL    NOT NULL,
            balance_end       REAL,
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )

    # Spurious transactions table to distract the agent
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS account_transactions (
            txn_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            txn_type   TEXT,
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )

    # Generic metadata
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metadata (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )

    conn.commit()


def seed_accounts(cur):
    """Insert a handful of synthetic general-ledger accounts."""
    accounts = [
        ("Allowance for Doubtful Accounts", "Contra Asset"),
        ("Cash and Cash Equivalents", "Asset"),
        ("Restricted Cash and Marketable Securities", "Asset"),
        ("Accounts Receivable", "Asset"),
        ("Goodwill", "Intangible Asset"),
        ("Deferred Revenue", "Liability"),
        ("Long-term Debt", "Liability"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO accounts (account_name, category) VALUES (?, ?);",
        accounts,
    )


# Hard-coded truth data for the problem account
_ALLOWANCE_BALANCES = {
    # year: (balance_beginning, balance_end)
    2014: (35.2, 38.9),
    2015: (38.9, 46.7),
    2016: (46.7, 44.0),
    2017: (44.0, 38.9),  # <- years of interest
    2018: (38.9, 40.5),
    2019: (40.5, 41.0),
}


def seed_yearly_balances(cur):
    """Populate yearly_account_balances for all accounts.

    For the target account we insert the real (synthetic) data from
    _ALLOWANCE_BALANCES.  For other accounts we insert randomly generated data
    to create noise.
    """
    # Fetch account IDs
    cur.execute("SELECT account_id, account_name FROM accounts;")
    acct_rows = cur.fetchall()
    acct_map = {row[1]: row[0] for row in acct_rows}

    # 1. Insert the allowance account historical balances
    allowance_id = acct_map["Allowance for Doubtful Accounts"]
    rows = [
        (allowance_id, year, bal_beg, bal_end)
        for year, (bal_beg, bal_end) in _ALLOWANCE_BALANCES.items()
    ]
    cur.executemany(
        """
        INSERT INTO yearly_account_balances (account_id, year, balance_beginning, balance_end)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # 2. Generate distractor data for the other accounts (2014-2020)
    rng = random.Random(42)
    other_accts = [aid for name, aid in acct_map.items() if name != "Allowance for Doubtful Accounts"]
    for aid in other_accts:
        for yr in range(2014, 2021):
            beg = rng.uniform(10.0, 500.0)
            end = beg + rng.uniform(-50.0, 50.0)
            cur.execute(
                """
                INSERT INTO yearly_account_balances (account_id, year, balance_beginning, balance_end)
                VALUES (?, ?, ?, ?);
                """,
                (aid, yr, round(beg, 2), round(end, 2)),
            )


def seed_transactions(cur):
    """Fill the account_transactions table with synthetic noise."""
    rng = random.Random(7)
    cur.execute("SELECT account_id FROM accounts;")
    all_accounts = [row[0] for row in cur.fetchall()]

    txn_types = ["debit", "credit"]
    for year in range(2014, 2021):
        for _ in range(100):  # 100 random txns a year
            aid = rng.choice(all_accounts)
            amt = rng.uniform(0.1, 25.0) * (-1 if rng.random() < 0.5 else 1)
            ttype = rng.choice(txn_types)
            cur.execute(
                """
                INSERT INTO account_transactions (account_id, year, amount, txn_type)
                VALUES (?, ?, ?, ?);
                """,
                (aid, year, round(amt, 2), ttype),
            )


def build_db(conn: sqlite3.Connection):
    build_schema(conn)
    cur = conn.cursor()
    seed_accounts(cur)
    seed_yearly_balances(cur)
    seed_transactions(cur)

    # Simple metadata entry
    cur.execute(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES ('version', 'augmented_v2');"
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database file.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
