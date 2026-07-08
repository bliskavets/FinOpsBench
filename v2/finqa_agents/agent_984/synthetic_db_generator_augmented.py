import sqlite3
import argparse
from pathlib import Path
from datetime import date


"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a more elaborate SQLite database that models a share-repurchase
program in significantly greater detail than the minimal version created in
`synthetic_db_generator.py`.

Schema overview
---------------
1. programs
   • program_id (PK)
   • name – human readable name of the programme
   • start_date – ISO date when authorisation started
   • authorised_amount_mil – Board authorised amount in *millions* USD

2. repurchase_transactions
   • txn_id (PK)
   • program_id – FK → programs.program_id
   • txn_date – ISO date of the individual open-market (or negotiated) buy-back
   • shares_repurchased_mil – number of shares bought (in *millions*) for this txn
   • dollars_spent_mil – cash paid for the txn (*millions* USD)

3. authorisation_adjustments  (not strictly needed for the answer but useful noise)
   • adj_id (PK)
   • program_id  – FK
   • adj_date – ISO date
   • delta_authorised_mil – positive/negative change to authorised_amount_mil
   • reason – free-text

4. dividend_history  (irrelevant distraction – never used by the correct plan)
   • id (PK)
   • record_date – ISO
   • payment_date – ISO
   • dividend_per_share – USD

The target figures (116.0 million shares; 3 948.2 million USD spent as of
2010-10-30) are *not* stored directly.  Instead they emerge from summing the
individual rows in `repurchase_transactions` having `txn_date ≤ 2010-10-30`.
A handful of extra rows dated **after** 2010-10-30 are inserted to act as
potential distractors.
"""

# ---------------------------------------------------------------------------
# Data to load – hard-coded for determinism
# ---------------------------------------------------------------------------
PROGRAM_DATA = {
    "name": "2004 Common Stock Repurchase Programme",
    "start_date": "2004-08-15",
    "authorised_amount_mil": 4000.0,  # $4 billion (matches disclosure)
}

# All share and dollar amounts expressed in *millions*
# (txn_date, shares_repurchased_mil, dollars_spent_mil)
PRE_2010_TXNS = [
    ("2004-12-31", 5.0, 150.0),   # $30.00/share
    ("2005-06-30", 4.0, 120.0),   # $30.00/share
    ("2006-03-15", 10.0, 320.0),  # $32.00/share
    ("2007-09-01", 20.0, 700.0),  # $35.00/share
    ("2008-05-20", 25.0, 850.0),  # $34.00/share
    ("2009-11-11", 30.0, 1020.0), # $34.00/share
    ("2010-08-30", 22.0, 788.2),  # ≈$35.83/share  (brings totals to target)
]

POST_2010_TXNS = [
    ("2011-02-14", 8.0, 280.0),   # noise — not part of 2010 total
    ("2012-07-20", 6.0, 210.0),   # noise
]

AUTHORISATION_ADJUSTMENTS = [
    ("2007-05-01", 1000.0, "Board increase of authorisation"),
    ("2009-12-15", -200.0, "Transfer to employee tax-withholding sub-programme"),
]

DIVIDENDS = [
    ("2008-03-03", "2008-03-17", 0.14),
    ("2009-03-02", "2009-03-16", 0.16),
    ("2010-03-01", "2010-03-15", 0.18),
]

# ---------------------------------------------------------------------------
# DB creation helpers
# ---------------------------------------------------------------------------

def _ensure_parent_dir(db_path: str):
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def create_augmented_db(db_path: str):
    _ensure_parent_dir(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables for idempotency
    for tbl in [
        "dividend_history",
        "authorisation_adjustments",
        "repurchase_transactions",
        "programs",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # ------------------------------------------------------------------
    # programmes table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE programs (
            program_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            start_date TEXT NOT NULL,
            authorised_amount_mil REAL NOT NULL
        );
        """
    )

    # Insert the single programme we model
    cur.execute(
        "INSERT INTO programs (name, start_date, authorised_amount_mil) VALUES (?, ?, ?);",
        (PROGRAM_DATA["name"], PROGRAM_DATA["start_date"], PROGRAM_DATA["authorised_amount_mil"]),
    )
    program_id = cur.lastrowid  # Capture for FK inserts

    # ------------------------------------------------------------------
    # repurchase_transactions table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE repurchase_transactions (
            txn_id INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id INTEGER NOT NULL,
            txn_date TEXT NOT NULL,
            shares_repurchased_mil REAL NOT NULL,
            dollars_spent_mil REAL NOT NULL,
            FOREIGN KEY (program_id) REFERENCES programs(program_id)
        );
        """
    )

    for row in PRE_2010_TXNS + POST_2010_TXNS:
        cur.execute(
            "INSERT INTO repurchase_transactions (program_id, txn_date, shares_repurchased_mil, dollars_spent_mil) "
            "VALUES (?, ?, ?, ?);",
            (program_id, *row),
        )

    # ------------------------------------------------------------------
    # authorisation_adjustments table (noise)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE authorisation_adjustments (
            adj_id INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id INTEGER NOT NULL,
            adj_date TEXT NOT NULL,
            delta_authorised_mil REAL NOT NULL,
            reason TEXT,
            FOREIGN KEY (program_id) REFERENCES programs(program_id)
        );
        """
    )

    for adj_date, delta, reason in AUTHORISATION_ADJUSTMENTS:
        cur.execute(
            "INSERT INTO authorisation_adjustments (program_id, adj_date, delta_authorised_mil, reason) "
            "VALUES (?, ?, ?, ?);",
            (program_id, adj_date, delta, reason),
        )

    # ------------------------------------------------------------------
    # dividend_history table (irrelevant distraction)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dividend_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_date TEXT NOT NULL,
            payment_date TEXT NOT NULL,
            dividend_per_share REAL NOT NULL
        );
        """
    )

    for record, payment, div in DIVIDENDS:
        cur.execute(
            "INSERT INTO dividend_history (record_date, payment_date, dividend_per_share) VALUES (?, ?, ?);",
            (record, payment, div),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("Augmented synthetic finance DB generator")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be created",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
