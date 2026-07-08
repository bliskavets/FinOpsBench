"""tools_augmented.py
A richer helper layer that exposes several human-readable tools on top of the
augmented synthetic_finance.db produced by synthetic_db_generator_augmented.py.
The tools are designed so that the correct answer (growth rate for 2015 level-3
fair-value balance) is reachable, yet an agent has to chain multiple calls and
navigate past distractors.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default DB file

# --------------------------------------------------------------------------- #
#                          INTERNAL LOW-LEVEL HELPERS                         #
# --------------------------------------------------------------------------- #

def _connect():
    return sqlite3.connect(DB_PATH)


def _get_account_id(account_name: str) -> Optional[int]:
    """Return the DB primary-key for a given account name (case-insensitive)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM accounts WHERE LOWER(account_name) = LOWER(?) LIMIT 1
            """,
            (account_name,),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
#                          PUBLIC TOOL FUNCTIONS                              #
# --------------------------------------------------------------------------- #


def search_accounts(keyword: str) -> List[str]:
    """
    Return a list of account names that contain the given keyword (case-insensitive).
    Example:
        search_accounts("level 3") -> ["Level 3 Fair Value Measurement"]
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        like_expr = f"%{keyword.lower()}%"
        cur.execute(
            """
            SELECT account_name FROM accounts
            WHERE LOWER(account_name) LIKE ?
            ORDER BY account_name COLLATE NOCASE
            """,
            (like_expr,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_balance_snapshot(account_name: str, snapshot_date: str) -> float:
    """
    Return the balance for the specified account on the exact snapshot_date
    (ISO yyyy-mm-dd). Raises ValueError if not found.
    """
    acc_id = _get_account_id(account_name)
    if acc_id is None:
        raise ValueError(f"Unknown account: {account_name}")
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance FROM balance_snapshots
            WHERE account_id = ? AND snapshot_date = ?
            LIMIT 1
            """,
            (acc_id, snapshot_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Snapshot not available for {account_name} on {snapshot_date}"
            )
        return float(row[0])
    finally:
        conn.close()


def list_snapshots_for_year(account_name: str, year: int) -> List[Tuple[str, float]]:
    """
    Return a list of (date, balance) tuples for all snapshots for a particular
    account within a calendar year.
    Dates are ISO-formatted strings. List is sorted chronologically.
    """
    acc_id = _get_account_id(account_name)
    if acc_id is None:
        raise ValueError(f"Unknown account: {account_name}")
    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT snapshot_date, balance
            FROM balance_snapshots
            WHERE account_id = ? AND snapshot_date BETWEEN ? AND ?
            ORDER BY snapshot_date
            """,
            (acc_id, start_date, end_date),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
    finally:
        conn.close()


def get_open_and_close_balances(account_name: str, year: int) -> Tuple[float, float]:
    """
    Convenience wrapper: fetch the opening (Jan-01) and closing (Dec-31) balances
    for the given account and year.
    """
    opening = get_balance_snapshot(account_name, f"{year}-01-01")
    closing = get_balance_snapshot(account_name, f"{year}-12-31")
    return opening, closing


def compute_percentage_growth(start_balance: float, end_balance: float) -> float:
    """Compute percentage growth from start_balance to end_balance."""
    if start_balance == 0:
        raise ZeroDivisionError("start_balance cannot be zero")
    return (end_balance - start_balance) / start_balance * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with a given number of decimals."""
    format_spec = f". {decimals}f".replace(" ", "")  # e.g. '.1f'
    return f"{value:{format_spec}}%"

# --------------------------------------------------------------------------- #
#                          ADDITIONAL / DISTRACTOR TOOLS                     #
# --------------------------------------------------------------------------- #


def get_total_cash_flow(account_name: str, year: int) -> float:
    """
    Sum of all cash-flow events (IN & OUT) recorded for an account in a given year.
    This information is *not* required for answering the current question, but it
    could mislead an uninformed agent into unnecessary exploration.
    """
    acc_id = _get_account_id(account_name)
    if acc_id is None:
        raise ValueError(f"Unknown account: {account_name}")
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM financial_events
            WHERE account_id = ? AND event_date BETWEEN ? AND ?
            """,
            (acc_id, f"{year}-01-01", f"{year}-12-31"),
        )
        row = cur.fetchone()
        return float(row[0] if row[0] is not None else 0.0)
    finally:
        conn.close()


# List of symbols that should be import-able when we do: `from tools_augmented import *`
__all__ = [
    "search_accounts",
    "get_balance_snapshot",
    "list_snapshots_for_year",
    "get_open_and_close_balances",
    "compute_percentage_growth",
    "format_percentage",
    # decoy
    "get_total_cash_flow",
]