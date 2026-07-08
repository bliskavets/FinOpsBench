import sqlite3
import random
from typing import List, Optional, Tuple, Dict

"""
Augmented Tools Layer
=====================
These tools constitute a thin, *human-readable* API on top of the
`synthetic_finance.db` **augmented** database produced by
`synthetic_db_generator_augmented.py`.

The design purposefully forces multi-hop retrieval for the information
needed to solve the task:
  1. Resolve an *account name* ➜ account_id (one hop)
  2. Retrieve the year-end balance for that account & year (second hop)
  3. Resolve an *income category name* ➜ category_id (third hop)
  4. Retrieve the income amount for that account/category/year (fourth hop)
  5. Compute the return using a purely arithmetic tool (fifth hop)

Additional helper tools are provided that *look* useful but actually mix
irrelevant information, increasing the search space for an agent that
fails to plan carefully.
"""

_DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(readonly: bool = True) -> sqlite3.Connection:
    uri_flag = "file:{}?mode=ro".format(_DB_PATH) if readonly else _DB_PATH
    return sqlite3.connect(uri_flag, uri=readonly)

# ---------------------------------------------------------------------------
# Core database-access tools (needed for the *correct* plan)
# ---------------------------------------------------------------------------

def get_account_id(account_name: str) -> Optional[int]:
    """Return the numeric account_id corresponding to *account_name*.

    Example
    -------
    >>> get_account_id("Investment Portfolio")
    2
    """
    query = "SELECT account_id FROM accounts WHERE account_name = ?;"
    with _get_connection() as conn:
        cur = conn.execute(query, (account_name,))
        row = cur.fetchone()
    return None if row is None else int(row[0])


def get_account_names() -> List[str]:
    """Return a list of all account names (could mislead the agent)."""
    query = "SELECT account_name FROM accounts ORDER BY account_id;"
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_balance_usd_mn(account_id: int, year: int) -> Optional[float]:
    """Return the year-end balance (in millions USD) for *account_id* & *year*."""
    query = """
        SELECT balance_usd_mn FROM balances
        WHERE account_id = ? AND year = ?;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (account_id, year)).fetchone()
    return None if row is None else float(row[0])


def get_category_id(category_name: str) -> Optional[int]:
    """Resolve *category_name* (e.g. "InterestIncome") to its integer id."""
    query = "SELECT category_id FROM income_categories WHERE category_name = ?;"
    with _get_connection() as conn:
        row = conn.execute(query, (category_name,)).fetchone()
    return None if row is None else int(row[0])


def list_income_categories() -> List[str]:
    """Return all available income category names (mostly noise)."""
    query = "SELECT category_name FROM income_categories ORDER BY category_id;"
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_income_amount(account_id: int, category_id: int, year: int) -> Optional[float]:
    """Return the income amount (in millions) for the triple *(acct, cat, year)*."""
    query = """
        SELECT amount_usd_mn FROM incomes
        WHERE account_id = ? AND category_id = ? AND year = ?;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (account_id, category_id, year)).fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Pure-logic tools (no DB access) – encourage extra hops
# ---------------------------------------------------------------------------

def compute_simple_return(numerator: float, denominator: float, *, as_percentage: bool = False) -> float:
    """Compute *numerator / denominator*.

    If *as_percentage* is ``True`` the value is multiplied by 100.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero.")
    result = numerator / denominator
    return result * 100 if as_percentage else result


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* (already in percent units) with *decimals* places.

    Example: ``format_percentage(1.536, 1)`` ➜ "1.5%""" 
    return f"{value:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distractor / convenience tools (not required by the optimal plan)
# ---------------------------------------------------------------------------

def get_total_interest_income(year: int) -> float:
    """Return the company-wide *total* of the 'InterestIncome' category for *year*.

    This aggregates over **all** accounts – a tempting but incorrect number
    for the task at hand."""
    cat_id = get_category_id("InterestIncome")
    query = """
        SELECT SUM(amount_usd_mn) FROM incomes
        WHERE category_id = ? AND year = ?;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (cat_id, year)).fetchone()
    return 0.0 if row is None or row[0] is None else float(row[0])


def get_random_account_balance(year: int) -> Tuple[str, float]:
    """Return a (name, balance) pair for a *random* account in *year*.

    Purely a distraction – the result is unlikely to be useful for solving
    the primary question."""
    names = get_account_names()
    chosen = random.choice(names)
    acct_id = get_account_id(chosen)
    bal = get_balance_usd_mn(acct_id, year)
    return chosen, (bal if bal is not None else float("nan"))
