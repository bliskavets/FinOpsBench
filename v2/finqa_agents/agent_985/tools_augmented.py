import sqlite3
import os
from typing import List, Tuple, Optional

"""
Augmented tools module
======================
This module exposes a richer set of high-level helper functions ("tools") that
an agent can call.  They intentionally require the agent to chain multiple
calls to arrive at the final answer.  Some tools are purely distractors and
provide information that is *not* required for solving the target task, making
reasoning more challenging.

IMPORTANT:  All tools return **copies** of data (primitive Python types) and do
not reveal direct SQL or table schemas to the agent.
"""

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called directly by an LLM)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic DB."""
    # Using URI mode=ro to protect the DB in shared environments.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Primary tools useful for the *correct* reasoning path
# ---------------------------------------------------------------------------

def list_balance_sheet_accounts(category: Optional[str] = None) -> List[str]:
    """Return a list of all account names present on the (synthetic) balance sheet.

    Parameters
    ----------
    category : str, optional
        If provided (e.g. "Assets", "Liabilities", "Equity"), filter the
        returned accounts to that high-level category.
    """
    query = "SELECT name FROM accounts" + (" WHERE category = ?" if category else "")
    params = (category,) if category else ()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return [row[0] for row in cur.fetchall()]

def get_account_id(account_name: str) -> int:
    """Return the internal numeric identifier for a given balance-sheet account.

    Example
    -------
    >>> get_account_id("Mortgage Servicing Rights")
    1
    """
    query = "SELECT id FROM accounts WHERE name = ?"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (account_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown account name: {account_name}")
        return int(row[0])

def get_yearly_balance_billion(account_id: int, year: int) -> float:
    """Return the *year-end* balance (in **billions** USD) for a specific
    account and year.
    """
    query = """
        SELECT amount_billion
          FROM yearly_balances
         WHERE account_id = ? AND year = ?
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (account_id, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly balance for account_id={account_id}, year={year}")
        return float(row[0])

def calculate_ratio(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* rounded to two decimal places.
    Division-by-zero is guarded against via an exception.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot divide by zero.")
    return round(numerator / denominator, 2)

# ---------------------------------------------------------------------------
# Secondary / distraction tools – not needed for the main solution
# ---------------------------------------------------------------------------

def get_quarterly_balances(account_id: int, year: int) -> List[Tuple[int, float]]:
    """Return a list of (quarter, amount_billion) tuples for the requested account.
    This data is *not* required for the MSRS ratio but may look tempting.
    """
    query = """
        SELECT quarter, amount_billion
          FROM quarterly_balances
         WHERE account_id = ? AND year = ?
         ORDER BY quarter
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (account_id, year))
        return [(int(q), float(val)) for q, val in cur.fetchall()]

def get_hybrid_instrument_difference(year: int) -> float:
    """Return the difference (unpaid_principal – fair_value) for hybrid financial
    instruments in the given year, in billions USD.  Purely a distractor.
    """
    query = "SELECT unpaid_principal_billion, fair_value_billion FROM hybrid_instruments WHERE year = ?"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("Year outside available hybrid instruments data")
        unpaid, fair_val = map(float, row)
        return round(unpaid - fair_val, 2)