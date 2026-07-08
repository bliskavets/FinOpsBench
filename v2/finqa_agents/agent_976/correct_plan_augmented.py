#!/usr/bin/env python3
"""
correct_plan_augmented.py  –  *fixed version*

This script produces the official answer to the question

    "what are the total current liabilities for 2013?"

using the augmented tool-layer that operates on top of an **augmented** SQLite
finance database.  The previous iteration failed because, at runtime, the file
`synthetic_finance.db` already existed **but** contained only the *minimal*
schema (table `balance_sheet_items`).  Consequently the augmented tools, which
expect an `accounts` table, crashed with
    sqlite3.OperationalError: no such table: accounts

The fix is straightforward:  before we invoke any augmented-layer tool we
*guarantee* that the correct database schema is present.  We do this by
attempting a lightweight integrity check and, if necessary, (re)building the
augmented database in-place.

No other logic changes are required – once the proper schema exists the tools
work as originally intended.
"""
from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# 1️⃣  Ensure that the **augmented** database exists and has the right schema
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database as _create_augmented_db

_DB_PATH = Path(os.getenv("FINANCE_DB", "synthetic_finance.db"))


def _ensure_augmented_db() -> None:
    """Create / rebuild the augmented database if the `accounts` table is missing."""
    needs_rebuild = False

    if not _DB_PATH.exists():
        needs_rebuild = True
    else:
        # Quick schema check – is table `accounts` present?
        try:
            with sqlite3.connect(_DB_PATH) as conn:
                cur = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='accounts' LIMIT 1;"
                )
                if cur.fetchone() is None:
                    needs_rebuild = True
        except sqlite3.DatabaseError:
            # Corrupted or non-SQLite file – safest is to rebuild
            needs_rebuild = True

    if needs_rebuild:
        _create_augmented_db(_DB_PATH)


# Call the guard **before** any tool that opens the DB is imported / executed.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import the augmented tool-layer (now guaranteed to function)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_current_liability_accounts,
    sum_account_amounts,
    get_long_term_debt_amount,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# 3️⃣  Core computation logic
# ---------------------------------------------------------------------------
FISCAL_YEAR = 2013

# According to the scenario definition, only these two current-liability lines
# constitute *total current liabilities*.
_RELEVANT_CURRENT_LIAB_NAMES = {
    "short-term borrowings",
    "current portion of long-term debt",
}


def compute_total_current_liabilities(year: int = FISCAL_YEAR) -> float:
    """Return the numeric sum (in millions) of the *relevant* current liabilities."""
    all_current = list_current_liability_accounts()  # [(account_id, account_name), ...]
    relevant_ids = [acc_id for acc_id, acc_nm in all_current if acc_nm.lower() in _RELEVANT_CURRENT_LIAB_NAMES]

    if len(relevant_ids) != 2:
        raise RuntimeError(
            "Augmented DB schema drift: expected exactly 2 specific current-liability accounts, "
            f"found {len(relevant_ids)}."
        )

    return sum_account_amounts(relevant_ids, year)


def compute_answer() -> str:
    """Multi-hop reasoning that yields the final answer string."""
    current_liabs = compute_total_current_liabilities()
    long_term_debt = get_long_term_debt_amount(FISCAL_YEAR)
    return calculate_percentage(current_liabs, long_term_debt, decimals=1)


# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute answer for augmented finance environment")
    parser.add_argument("--output", required=True, type=Path, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()
    args.output.write_text(answer)


if __name__ == "__main__":
    main()
