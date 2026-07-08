"""
Augmented Tools Library (tools_augmented.py)
===========================================
These helper functions are the *only* sanctioned interface that an automated
agent may invoke to interrogate the underlying SQLite ledger produced by
`synthetic_db_generator_augmented.py`.  **Raw SQL is strictly disallowed.**

The collection purposefully contains a blend of useful and distracting
capabilities.  A successful reasoning chain will discover and leverage the
appropriate subset to retrieve the year-end allowance balances for the
Accounts-Receivable Allowance account (code ``AR-ALW``), then compute the
percentage change from 2009 to 2010.

All monetary amounts are stored in **thousands of US dollars** (USD-k).
"""
from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import Dict, List, Tuple

_DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal utility – shared cached DB connection
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _get_conn(db_path: str = _DEFAULT_DB_PATH):  # pragma: no cover
    """Return a cached sqlite3.Connection instance (read-only usage)."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Account-oriented discovery helpers
# ---------------------------------------------------------------------------

def list_accounts(db_path: str = _DEFAULT_DB_PATH) -> List[Tuple[str, str]]:
    """Return a list of *(account_code, account_name)* available in the ledger."""
    cur = _get_conn(db_path).cursor()
    cur.execute("SELECT account_code, account_name FROM accounts ORDER BY account_code;")
    return [(row["account_code"], row["account_name"]) for row in cur.fetchall()]


def get_account_id(account_code: str, db_path: str = _DEFAULT_DB_PATH) -> int:
    """Map an *account_code* (e.g. "AR-ALW") to its internal numeric identifier."""
    cur = _get_conn(db_path).cursor()
    cur.execute("SELECT account_id FROM accounts WHERE account_code = ?;", (account_code,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Account code '{account_code}' not found.")
    return int(row["account_id"])


# ---------------------------------------------------------------------------
# Journal extraction helpers
# ---------------------------------------------------------------------------

def get_journal_entries(
    account_code: str,
    *,
    entry_type: str | None = None,
    fiscal_year: int | None = None,
    db_path: str = _DEFAULT_DB_PATH,
) -> List[Dict]:
    """Retrieve journal entry rows filtered by *account_code* and optional criteria.

    Returns a list of dictionaries with keys: ``fiscal_year``, ``entry_type``,
    and ``amount_usd_k``.
    """
    acc_id = get_account_id(account_code, db_path=db_path)
    sql = [
        "SELECT fiscal_year, entry_type, amount_usd_k FROM allowance_journal WHERE account_id = ?"
    ]
    params: List = [acc_id]
    if entry_type:
        sql.append("AND entry_type = ?")
        params.append(entry_type)
    if fiscal_year:
        sql.append("AND fiscal_year = ?")
        params.append(fiscal_year)
    sql.append("ORDER BY fiscal_year, entry_type;")
    cur = _get_conn(db_path).cursor()
    cur.execute(" ".join(sql), params)
    rows = cur.fetchall()
    return [dict(row) for row in rows]


def get_allowance_end_balance(account_code: str, year: int, db_path: str = _DEFAULT_DB_PATH) -> int:
    """Return the *END* journal amount for *account_code* in *year* (USD-k)."""
    entries = get_journal_entries(account_code, entry_type="END", fiscal_year=year, db_path=db_path)
    if not entries:
        raise ValueError(f"No END entry for {account_code} in {year}.")
    # There should be exactly one; take first.
    return int(entries[0]["amount_usd_k"])

# ---------------------------------------------------------------------------
# Numeric helpers
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: int | float, old_value: int | float) -> float:
    """Compute ``(new − old) / old * 100``.  Negative result ⇒ decrease."""
    if old_value == 0:
        raise ValueError("Cannot compute percentage change when denominator is zero.")
    return (new_value - old_value) / old_value * 100

# ---------------------------------------------------------------------------
# Distraction / exploratory helpers (non-essential)
# ---------------------------------------------------------------------------

def get_random_noise_account(db_path: str = _DEFAULT_DB_PATH) -> Tuple[str, str]:
    """Return (account_code, account_name) for a randomly chosen *non-AR* allowance account.

    The function encourages exploration paths that may not be directly useful
    to the final answer.
    """
    cur = _get_conn(db_path).cursor()
    cur.execute(
        """
        SELECT account_code, account_name
        FROM   accounts
        WHERE  account_code <> 'AR-ALW'
        ORDER BY RANDOM()
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    return (row["account_code"], row["account_name"]) if row else ("", "")


__all__ = [
    # Core discovery
    "list_accounts",
    "get_account_id",
    "get_journal_entries",
    "get_allowance_end_balance",
    # Math helper
    "compute_percentage_change",
    # Distraction helper
    "get_random_noise_account",
]