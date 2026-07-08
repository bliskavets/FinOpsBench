import sqlite3
from typing import List, Tuple

"""
--------------------------------------------------------------------------------
 tools_augmented.py
--------------------------------------------------------------------------------
 High-level helper functions ("tools") an autonomous agent may invoke while
 reasoning about the synthetic *augmented* finance database.  Raw SQL access is
 NOT granted – the agent must work exclusively through these abstractions.

 The tools are intentionally granular so that answering the target question
 (percent decline in the allowance for doubtful accounts from 2016→2017)
 requires *multiple* steps:

   1. Resolve the internal account_id of the relevant ledger account.
   2. Query its beginning-of-year balances for 2016 and 2017 separately.
   3. Feed the two numbers into a generic percentage-change calculator.

 A handful of additional, distracting utilities are provided to increase the
 search space and potential reasoning paths.
--------------------------------------------------------------------------------
"""

DB_PATH = "synthetic_finance.db"  # default path – the evaluation harness builds the DB here


# -----------------------------------------------------------------------------
# Low-level helper (internal use only)
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a sqlite3 connection to the *read-only* synthetic DB."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------------------------------------------------------
# Core information-retrieval tools (essential for the correct plan)
# -----------------------------------------------------------------------------

def get_account_id_by_name(account_name: str) -> int:
    """Resolve an account's internal identifier given its canonical name.

    Parameters
    ----------
    account_name : str
        The `account_name` as stored in the `accounts` dimension table.

    Returns
    -------
    int
        The corresponding `account_id`.
    """
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT account_id FROM accounts WHERE account_name = ?;", (account_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Account '{account_name}' not found in chart of accounts.")
        return int(row["account_id"])
    finally:
        conn.close()


def get_beginning_balance(account_id: int, year: int) -> float:
    """Fetch the beginning-of-year balance for a given account and fiscal year."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT balance_beginning
            FROM yearly_account_balances
            WHERE account_id = ? AND year = ?;
            """,
            (account_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Balance not found for account_id={account_id}, year={year}.")
        return float(row["balance_beginning"])
    finally:
        conn.close()


def calculate_percent_change(previous_balance: float, current_balance: float) -> float:
    """Return percentage change from `previous_balance` → `current_balance`."""
    if previous_balance == 0:
        raise ZeroDivisionError("Previous balance is zero; cannot compute percent change.")
    return (current_balance - previous_balance) / previous_balance * 100.0


# -----------------------------------------------------------------------------
# Supplementary / distracting utilities
# -----------------------------------------------------------------------------

def list_all_accounts() -> List[str]:
    """Return a list with the names of every account in the ledger."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT account_name FROM accounts ORDER BY account_name ASC;")
        return [row["account_name"] for row in cur.fetchall()]
    finally:
        conn.close()


def get_account_category(account_name: str) -> str:
    """Return the `category` (Asset, Liability, etc.) for a given account."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT category FROM accounts WHERE account_name = ?;", (account_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Account '{account_name}' not found.")
        return row["category"]
    finally:
        conn.close()


def get_total_transactions(account_name: str, year: int) -> float:
    """Aggregate the *absolute* value of all transactions for an account/year.

    Note: This function is *irrelevant* to the target question but serves as a
    plausible decoy path for the agent.
    """
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT account_id FROM accounts WHERE account_name = ?;", (account_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("Invalid account name provided.")
        aid = int(row["account_id"])

        cur = conn.execute(
            """
            SELECT SUM(ABS(amount)) AS total
            FROM account_transactions
            WHERE account_id = ? AND year = ?;
            """,
            (aid, year),
        )
        total = cur.fetchone()["total"]
        return float(total) if total is not None else 0.0
    finally:
        conn.close()
