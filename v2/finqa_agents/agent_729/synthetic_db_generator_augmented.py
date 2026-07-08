import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds upon the minimal database created in the
first phase and purposefully introduces a more elaborate schema with
additional, potentially distracting, information.  The essential facts
required to answer the target question remain present but are now buried in
richer, more realistic bookkeeping detail.

Schema Overview
===============
1. accounts
   • account_id      INTEGER  PRIMARY KEY
   • account_code    TEXT UNIQUE  (e.g., "AR-ALW")
   • account_name    TEXT

2. allowance_journal
   • entry_id        INTEGER  PRIMARY KEY
   • account_id      INTEGER  REFERENCES accounts(account_id)
   • fiscal_year     INTEGER              -- e.g., 2010
   • entry_type      TEXT                 -- BEGIN, INCREASE, RECOVERY, END
   • amount_usd_k    INTEGER              -- stored in *thousands* of USD
   • note            TEXT                 -- free-form commentary

Only the rows whose account_code == "AR-ALW" and entry_type == "END" are
actually needed to compute the required percentage change, but many extra
rows for other allowance-style accounts are added to increase complexity.
"""

# -------------------------------------------------------------
# Constants (authoritative data pulled from the scenario text)
# -------------------------------------------------------------
AR_ALLOWANCE_EVENTS: List[Tuple[int, str, int]] = [
    # (fiscal_year, entry_type, amount_usd_k)
    (2008, "BEGIN",    8850),
    (2008, "INCREASE", 12059),
    (2008, "RECOVERY", -9427),
    (2008, "END",      11482),

    (2009, "BEGIN",    11482),
    (2009, "INCREASE", 26771),
    (2009, "RECOVERY", -9733),
    (2009, "END",      28520),

    (2010, "BEGIN",    28520),
    (2010, "INCREASE", 16219),
    (2010, "RECOVERY", -22234),
    (2010, "END",      22505),
]

# Extra, irrelevant accounts (noise)
NOISE_ACCOUNTS = [
    ("LN-ALW", "Loan Loss Allowance"),
    ("RG-ALW", "Regulatory Allowance Reserve"),
    ("EQ-ALW", "Equipment Lease Allowance"),
]

# We will create random journal entries for these noise accounts so that the
# agent must learn to focus on the correct account.
ENTRY_TYPES = ["BEGIN", "INCREASE", "RECOVERY", "END"]

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur  = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS allowance_journal;
        DROP TABLE IF EXISTS accounts;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE accounts (
            account_id   INTEGER PRIMARY KEY,
            account_code TEXT UNIQUE NOT NULL,
            account_name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE allowance_journal (
            entry_id     INTEGER PRIMARY KEY,
            account_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            entry_type   TEXT    NOT NULL,
            amount_usd_k INTEGER NOT NULL,
            note         TEXT,
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the primary account first so we know its id (AR-ALW)
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT INTO accounts (account_code, account_name) VALUES (?, ?);",
        ("AR-ALW", "Accounts Receivable Allowance")
    )
    ar_account_id = cur.lastrowid

    # Populate journal with authoritative AR allowance data
    cur.executemany(
        """
        INSERT INTO allowance_journal (
            account_id, fiscal_year, entry_type, amount_usd_k, note
        ) VALUES (?, ?, ?, ?, ?);
        """,
        [ (ar_account_id, yr, etype, amt, "Authoritative data from scenario")
          for yr, etype, amt in AR_ALLOWANCE_EVENTS ]
    )

    # ------------------------------------------------------------------
    # Insert noise accounts & random journal entries
    # ------------------------------------------------------------------
    rng = random.Random(42)  # deterministic noise
    for acc_code, acc_name in NOISE_ACCOUNTS:
        cur.execute(
            "INSERT INTO accounts (account_code, account_name) VALUES (?, ?);",
            (acc_code, acc_name)
        )
        acc_id = cur.lastrowid

        # Generate random-ish entries for 2007-2012
        for year in range(2007, 2013):
            base = rng.randint(5_000, 40_000)
            # Ensure that BEGIN + INCREASE + RECOVERY roughly equals END but with small noise
            begin_val    = base
            increase_val = rng.randint(1_000, 20_000)
            recovery_val = -rng.randint(500, 15_000)
            end_val      = begin_val + increase_val + recovery_val + rng.randint(-1_000, 1_000)

            for etype, amount in zip(ENTRY_TYPES, [begin_val, increase_val, recovery_val, end_val]):
                cur.execute(
                    """
                    INSERT INTO allowance_journal (
                        account_id, fiscal_year, entry_type, amount_usd_k, note
                    ) VALUES (?, ?, ?, ?, ?);
                    """,
                    (acc_id, year, etype, amount, "Synthetic noise entry")
                )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic_finance.db with expanded schema and data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be written (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic database successfully written to {args.output}")


if __name__ == "__main__":
    main()
