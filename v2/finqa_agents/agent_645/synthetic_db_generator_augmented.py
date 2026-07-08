import argparse
import sqlite3
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script produces a *richer* SQLite database than the minimal one created in
`synthetic_db_generator.py`.  The goal is to introduce additional entities and
relationships so that the path an agent must follow to obtain the answer is
longer (i.e., involves more hops & joins).

Schema Overview
===============
1. contract_types
   - id      : INTEGER PRIMARY KEY
   - name    : TEXT UNIQUE -- e.g. "interest rate swaps"

2. derivative_balances
   - id             : INTEGER PRIMARY KEY
   - contract_id    : INTEGER  -- FK -> contract_types.id
   - year           : INTEGER  -- e.g. 2009
   - metric         : TEXT     -- e.g. "aocl" (Accumulated Other Comprehensive Loss)
   - balance        : INTEGER  -- value in *thousands*
   - FOREIGN KEY(contract_id) REFERENCES contract_types(id)

3. fair_value_hierarchy  (noise / distraction table)
   - id           : INTEGER PRIMARY KEY
   - contract_id  : INTEGER  -- FK -> contract_types.id
   - year         : INTEGER
   - level        : INTEGER  -- 1, 2 or 3
   - technique    : TEXT     -- e.g. "income approach"

Only `contract_types` and `derivative_balances` are *required* to compute the
answer, but the presence of `fair_value_hierarchy` and extra rows/metrics adds
realism and potential traps for an LLM agent.

The correct data needed for the task:
   contract   year   metric   balance
   ----------------------------------
   interest rate swaps   2009   aocl   13053
   interest rate swaps   2008   aocl   18874

All other inserted rows are decoys.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_fresh_db(db_path: str):
    """Remove any pre-existing DB file so generation is deterministic."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _execute_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


# ---------------------------------------------------------------------------
# Main DB creation routine
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str = "synthetic_finance.db"):  # default matches tooling env
    _ensure_fresh_db(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------ Create tables ------------------
    cur.execute(
        """
        CREATE TABLE contract_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE derivative_balances (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric      TEXT NOT NULL,
            balance     INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES contract_types(id)
        )
        """
    )

    # Distraction table that is *not* needed to solve the task
    cur.execute(
        """
        CREATE TABLE fair_value_hierarchy (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            level       INTEGER NOT NULL,
            technique   TEXT NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES contract_types(id)
        )
        """
    )

    # ------------------ Populate contract_types ------------------
    contract_names = [
        "interest rate swaps",
        "currency swaps",
        "equity forwards",
        "total return swaps",
        "commodity futures",
    ]
    _execute_many(
        conn,
        "INSERT INTO contract_types (name) VALUES (?)",
        [(name,) for name in contract_names],
    )

    # Helper: map contract name -> id for FK inserts
    cur.execute("SELECT id, name FROM contract_types")
    contract_id_lookup = {name: cid for cid, name in cur.fetchall()}

    # ------------------ Populate derivative_balances ------------------
    # Core rows needed for answer (metric: Accumulated Other Comprehensive Loss -> "aocl")
    core_rows = [
        (contract_id_lookup["interest rate swaps"], 2009, "aocl", 13053),
        (contract_id_lookup["interest rate swaps"], 2008, "aocl", 18874),
    ]

    # Additional decoy rows
    decoy_rows = [
        # Same contract, different metric
        (contract_id_lookup["interest rate swaps"], 2009, "net_income_effect", 2200),
        (contract_id_lookup["interest rate swaps"], 2008, "net_income_effect", 1950),
        # Same metric, different contract
        (contract_id_lookup["currency swaps"], 2009, "aocl", 7000),
        (contract_id_lookup["currency swaps"], 2008, "aocl", 6500),
        # Other contracts & years
        (contract_id_lookup["equity forwards"], 2009, "aocl", 9000),
        (contract_id_lookup["equity forwards"], 2008, "aocl", 8800),
        (contract_id_lookup["total return swaps"], 2010, "aocl", 4100),
        (contract_id_lookup["commodity futures"], 2011, "aocl", 5000),
    ]

    _execute_many(
        conn,
        "INSERT INTO derivative_balances (contract_id, year, metric, balance) VALUES (?,?,?,?)",
        core_rows + decoy_rows,
    )

    # ------------------ Populate fair_value_hierarchy (noise) ------------------
    fv_rows = [
        (contract_id_lookup["interest rate swaps"], 2009, 2, "income approach"),
        (contract_id_lookup["interest rate swaps"], 2008, 2, "market approach"),
        (contract_id_lookup["currency swaps"], 2009, 2, "income approach"),
        (contract_id_lookup["equity forwards"], 2008, 3, "option pricing"),
    ]
    _execute_many(
        conn,
        "INSERT INTO fair_value_hierarchy (contract_id, year, level, technique) VALUES (?,?,?,?)",
        fv_rows,
    )

    conn.close()

# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
