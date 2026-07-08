import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This *augmented* database generator creates a significantly more detailed
financial schema than the minimal one used in the non-augmented environment.

The correct answer (40.5 %) is still obtainable, but now the data is buried
inside a realistic set of relational tables and additional noise rows that are
irrelevant for the final calculation.  The path to the answer therefore
requires multiple joins / look-ups.

Schema (main tables):

1. companies
   id INTEGER PRIMARY KEY
   name TEXT

2. segments
   id INTEGER PRIMARY KEY
   company_id INTEGER  → companies(id)
   name TEXT                    -- e.g. "Utility", "Non-Utility Nuclear"

3. accounts
   id INTEGER PRIMARY KEY
   name TEXT                    -- e.g. "Other Income", "Taxes Other Than Income"

4. segment_financials
   id INTEGER PRIMARY KEY
   segment_id INTEGER   → segments(id)
   account_id INTEGER   → accounts(id)
   year INTEGER
   amount_million REAL         -- values in millions of dollars

5. macroeconomic_indicators  (completely irrelevant – extra noise)
   id INTEGER PRIMARY KEY
   indicator TEXT              -- e.g. "CPI YoY%"
   year INTEGER
   value REAL

The only *crucial* rows for answering the question are those where
segment.name = "Utility", account.name = "Other Income", and year ∈ {2005, 2006}.
They contain 111 and 156, respectively.
All other rows are decoys to increase environment complexity.
"""

DB_FILE_DEFAULT = "synthetic_finance.db"


# --------------------------------------------------------------------------------------
# Helper functions to insert data
# --------------------------------------------------------------------------------------

def insert_many(cur, query: str, rows: List[Tuple]):
    """Tiny wrapper around executemany with commit."""
    cur.executemany(query, rows)


# --------------------------------------------------------------------------------------
# Main generator logic
# --------------------------------------------------------------------------------------

def create_augmented_database(path: str = DB_FILE_DEFAULT):
    # Always start from a clean slate
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys (good practice, though not strictly necessary here)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE segments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE accounts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE segment_financials(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        );

        CREATE TABLE macroeconomic_indicators(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference tables (companies, segments, accounts)
    # ------------------------------------------------------------------
    cur.execute("INSERT INTO companies(name) VALUES (?)", ("Entergy Corporation",))
    company_id = cur.lastrowid

    segment_names = [
        "Utility",
        "Non-Utility Nuclear",
        "Parent & Other",
        "International",
    ]
    segment_rows = [(company_id, name) for name in segment_names]
    insert_many(cur, "INSERT INTO segments(company_id, name) VALUES (?, ?)", segment_rows)

    # Build dict: segment_name -> id for later use
    cur.execute("SELECT id, name FROM segments")
    segment_id_map = {name: seg_id for seg_id, name in cur.fetchall()}

    account_names = [
        "Other Income",
        "Taxes Other Than Income",
        "Operating & Maintenance Expenses",
        "Interest Charges",
    ]
    insert_many(cur, "INSERT INTO accounts(name) VALUES (?)", [(n,) for n in account_names])

    cur.execute("SELECT id, name FROM accounts")
    account_id_map = {name: acc_id for acc_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate segment_financials – include lots of decoy data
    # ------------------------------------------------------------------
    random.seed(42)  # deterministic noise

    years = list(range(2003, 2008))

    rows_financials: List[Tuple] = []
    for seg_name in segment_names:
        for acc_name in account_names:
            for yr in years:
                # Default pseudo-random amount between 50 and 800 (millions)
                base = random.uniform(50, 800)
                amount = round(base, 2)

                # Inject the *true* values for our target account/segment/years
                if (
                    seg_name == "Utility"
                    and acc_name == "Other Income"
                    and yr in (2005, 2006)
                ):
                    amount = 111.0 if yr == 2005 else 156.0

                rows_financials.append(
                    (
                        segment_id_map[seg_name],
                        account_id_map[acc_name],
                        yr,
                        amount,
                    )
                )

    insert_many(
        cur,
        """
        INSERT INTO segment_financials(segment_id, account_id, year, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        rows_financials,
    )

    # ------------------------------------------------------------------
    # Populate macroeconomic indicators with irrelevant noise
    # ------------------------------------------------------------------
    indicators = ["CPI YoY%", "GDP Growth%", "Unemployment%"]
    macro_rows = []
    for yr in years:
        for ind in indicators:
            value = round(random.uniform(-2, 8), 2)
            macro_rows.append((ind, yr, value))

    insert_many(
        cur,
        "INSERT INTO macroeconomic_indicators(indicator, year, value) VALUES (?, ?, ?);",
        macro_rows,
    )

    # Commit & close
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default=DB_FILE_DEFAULT,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
