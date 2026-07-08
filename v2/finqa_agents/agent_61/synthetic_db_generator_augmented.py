import argparse
import sqlite3
from typing import List, Tuple

"""
This *augmented* database generator builds upon the minimal version that
contained a single table.  To increase the level of indirection (and thus
the reasoning hops an agent must perform), the information required to
re-construct the total loan portfolio is now split across multiple tables
and intermixed with additional, irrelevant data.

Schema overview
===============
1. loan_component_meta
   * component_code   – short unique code (PK)
   * component_name   – human-readable name (for realism only)

2. loan_component_balance
   * id               – PK
   * snapshot_date    – ISO date string (e.g. "2014-12-31")
   * component_code   – FK → loan_component_meta.component_code
   * balance_billion  – outstanding balance for that component at that date

3. loan_component_share
   * snapshot_date    – ISO date string (composite PK)
   * component_code   – FK → loan_component_meta.component_code (composite PK)
   * share_percent    – what % of the **total** loan portfolio this component
                         represents at that snapshot date

Notice that the total portfolio **amount** is *not* stored explicitly for
2014-12-31.  It can only be derived by combining rows from the `balance` and
`share` tables.  A rational agent therefore has to:
   a) pick the right component (home-equity / HELOC),
   b) retrieve its balance and percentage, and
   c) compute `total = balance / (share/100)`.

Extra components and historical dates are inserted purely as distractors so
that naive agents following the first obvious path might arrive at an
incorrect answer.
"""

# ---------------------------------------------------------------------------
# Helper functions for data generation
# ---------------------------------------------------------------------------

def insert_component_meta(cur: sqlite3.Cursor, meta_rows: List[Tuple[str, str]]):
    cur.executemany(
        """INSERT INTO loan_component_meta (component_code, component_name)
               VALUES (?, ?);""",
        meta_rows,
    )


def insert_balances(
    cur: sqlite3.Cursor, balance_rows: List[Tuple[str, str, float]]
):
    cur.executemany(
        """INSERT INTO loan_component_balance
               (snapshot_date, component_code, balance_billion)
               VALUES (?, ?, ?);""",
        balance_rows,
    )


def insert_shares(
    cur: sqlite3.Cursor, share_rows: List[Tuple[str, str, float]]
):
    cur.executemany(
        """INSERT INTO loan_component_share
               (snapshot_date, component_code, share_percent)
               VALUES (?, ?, ?);""",
        share_rows,
    )


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old structures to keep script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS loan_component_share;
        DROP TABLE IF EXISTS loan_component_balance;
        DROP TABLE IF EXISTS loan_component_meta;
        """
    )

    # Create meta table
    cur.execute(
        """CREATE TABLE loan_component_meta (
                component_code TEXT PRIMARY KEY,
                component_name TEXT NOT NULL
            );"""
    )

    # Create balance table
    cur.execute(
        """CREATE TABLE loan_component_balance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL,
                component_code TEXT NOT NULL,
                balance_billion REAL NOT NULL,
                FOREIGN KEY (component_code) REFERENCES loan_component_meta(component_code)
            );"""
    )

    # Create share table
    cur.execute(
        """CREATE TABLE loan_component_share (
                snapshot_date TEXT NOT NULL,
                component_code TEXT NOT NULL,
                share_percent REAL NOT NULL,
                PRIMARY KEY (snapshot_date, component_code),
                FOREIGN KEY (component_code) REFERENCES loan_component_meta(component_code)
            );"""
    )

    # ------------------------------------------------------------------
    # Populate reference data
    # ------------------------------------------------------------------
    components = [
        ("HELOC", "Home-Equity Lines of Credit"),
        ("MORT", "Residential Mortgages"),
        ("CC", "Credit Card Loans"),
        ("AUTO", "Auto Loans"),
        ("COM", "Commercial Loans"),
    ]
    insert_component_meta(cur, components)

    # Helper: given total & percentage return balance so values are consistent
    def pct_to_amt(total: float, pct: float) -> float:
        return round(total * pct / 100.0, 2)

    # ------------- Snapshot 2014-12-31 (the one relevant to the answer)
    total_2014 = 34.7 / 0.17 * 100  # 34.7 billion is 17% → total ≈ 204.12
    # Define shares (must sum to 100 for realism)
    shares_2014 = {
        "HELOC": 17.0,
        "MORT": 48.0,
        "CC": 10.0,
        "AUTO": 8.0,
        "COM": 17.0,
    }

    # Insert balances & shares for 2014
    balance_rows_2014 = [
        ("2014-12-31", code, pct_to_amt(total_2014, pct))
        for code, pct in shares_2014.items()
    ]
    share_rows_2014 = [
        ("2014-12-31", code, pct) for code, pct in shares_2014.items()
    ]

    # ------------- Snapshot 2013-12-31 (historical / distractor)
    total_2013 = 34.1 / 0.17 * 100  # ≈ 200.59
    shares_2013 = {
        "HELOC": 17.0,
        "MORT": 47.0,
        "CC": 11.0,
        "AUTO": 9.0,
        "COM": 16.0,
    }

    balance_rows_2013 = [
        ("2013-12-31", code, pct_to_amt(total_2013, pct))
        for code, pct in shares_2013.items()
    ]
    share_rows_2013 = [
        ("2013-12-31", code, pct) for code, pct in shares_2013.items()
    ]

    # ------------- Insert everything
    insert_balances(cur, balance_rows_2014 + balance_rows_2013)
    insert_shares(cur, share_rows_2014 + share_rows_2013)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated sqlite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
