import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script constructs a *richer* synthetic SQLite database that mirrors a
small-scale finance data-warehouse.  The schema is purposely more elaborate
than what is strictly required to answer the question so that an agent has to
navigate additional structure and potentially distracting records.

Even though the schema is larger, the *only* data that ultimately matters to
answer the target question (average bad-debt allowance for the past three
years) are the three rows for the BAD_DEBT allowance type for fiscal-years
2012, 2011 and 2010.  Everything else is noise.

Schema
======
1. allowance_type
       id           INTEGER  PK
       code         TEXT     UNIQUE   -- e.g. "BAD_DEBT"
       description  TEXT

2. allowance_balance
       id                 INTEGER PK
       type_id            INTEGER   -- FK -> allowance_type(id)
       fiscal_year        INTEGER
       balance_thousand   INTEGER   -- ending balance @ 31-Dec, in thousands

3. revenue_by_year            (distractor table)
       fiscal_year        INTEGER PK
       revenue_million    INTEGER

4. expense_by_year            (distractor table)
       fiscal_year        INTEGER PK
       expense_million    INTEGER

All tables beyond #1 and #2 are *irrelevant* for the correct computation, they
exists solely to add complexity.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _execute_many(cur: sqlite3.Cursor, query: str, rows: List[Tuple]):
    """Convenience wrapper around executemany with commit afterwards."""
    cur.executemany(query, rows)

# ---------------------------------------------------------------------------
# Core DB construction routine
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str) -> None:
    """Create the augmented synthetic finance database at *db_path*."""
    # Ensure idempotency – wipe previous DB if present
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Core tables needed for the answer
    cur.execute(
        """
        CREATE TABLE allowance_type (
            id          INTEGER PRIMARY KEY,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE allowance_balance (
            id               INTEGER PRIMARY KEY,
            type_id          INTEGER NOT NULL,
            fiscal_year      INTEGER NOT NULL,
            balance_thousand INTEGER NOT NULL,
            FOREIGN KEY(type_id) REFERENCES allowance_type(id)
        );
        """
    )

    # 2. Additional distracting tables
    cur.execute(
        """
        CREATE TABLE revenue_by_year (
            fiscal_year      INTEGER PRIMARY KEY,
            revenue_million  INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expense_by_year (
            fiscal_year      INTEGER PRIMARY KEY,
            expense_million  INTEGER
        );
        """
    )

    # --------------------------------------------------------------------
    # Populate tables
    # --------------------------------------------------------------------

    # 2.1 allowance_type rows
    allowance_types = [
        (1, "BAD_DEBT", "Allowance for doubtful accounts"),
        (2, "INVENTORY", "Inventory obsolescence reserve"),
        (3, "WARRANTY", "Warranty liability reserve"),
    ]
    _execute_many(cur, "INSERT INTO allowance_type VALUES (?,?,?);", allowance_types)

    # 2.2 allowance_balance rows – insert *many* irrelevant rows plus the three
    #      key ones.
    allowance_balances: List[Tuple] = []

    # Key rows for BAD_DEBT (type_id = 1)
    key_rows = [
        (1, 1, 2010, 22505),
        (2, 1, 2011, 24412),
        (3, 1, 2012, 20406),
    ]
    allowance_balances.extend(key_rows)

    # Noise rows for other allowance types (years 2008-2014)
    row_id = 4
    import random

    random.seed(42)  # deterministic pseudo-random values

    for type_id in (2, 3):
        for yr in range(2008, 2015):
            allowance_balances.append(
                (row_id, type_id, yr, random.randint(10000, 40000))
            )
            row_id += 1

    # Also add extra BAD_DEBT entries for *older* years to misdirect (not the
    # past three years by definition)
    for yr in (2007, 2008, 2009):
        allowance_balances.append(
            (row_id, 1, yr, random.randint(15000, 35000))
        )
        row_id += 1

    _execute_many(
        cur,
        "INSERT INTO allowance_balance(id, type_id, fiscal_year, balance_thousand) VALUES (?,?,?,?);",
        allowance_balances,
    )

    # 2.3 Populate revenue/expense distractor tables
    rev_rows, exp_rows = [], []
    for yr in range(2008, 2015):
        rev_rows.append((yr, random.randint(100000, 500000)))
        exp_rows.append((yr, random.randint(50000, 300000)))

    _execute_many(cur, "INSERT INTO revenue_by_year VALUES (?,?);", rev_rows)
    _execute_many(cur, "INSERT INTO expense_by_year VALUES (?,?);", exp_rows)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where DB will be stored"
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()