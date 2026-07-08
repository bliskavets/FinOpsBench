"""tools_augmented.py
A richer set of helper-functions ("tools") that an agent can invoke when it
interacts with the *augmented* synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The design purposefully breaks the path to the final answer into several hops:
1. Identify the relevant company ID.
2. Inspect the company accounts and locate the money-pool account ID.
3. Pull the raw balances for that specific account and year window.
4. Filter to payables and sum them.

Alongside the genuinely useful tools, a handful of "decoy" helpers expose
credit-facility data or accounts from other companies – information that is not
needed to solve the task but may lure a poorly-reasoned agent down the wrong
path.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal DB helper
# ---------------------------------------------------------------------------

def _conn(db_path: str = DB_PATH):
    """Return a *read-only* SQLite connection (URI mode)."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Exposed tools – each function carries a docstring that the LLM will see.
# ---------------------------------------------------------------------------

# --- 1. Company discovery ---------------------------------------------------

def list_companies() -> List[Tuple[int, str]]:
    """Return a list of all companies stored in the finance database.
    Each entry is a tuple `(company_id, company_name)`.  Useful as a first step
    to discover the identifier required by other tools.
    """
    with _conn() as con:
        rows = con.execute("SELECT id, name FROM companies ORDER BY name ASC;").fetchall()
    return [(int(r[0]), str(r[1])) for r in rows]


def find_companies_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Fuzzy search helper: return `(id, name)` pairs where the company name
    contains the *case-insensitive* keyword provided.
    """
    kw = f"%{keyword.lower()}%"
    with _conn() as con:
        rows = con.execute(
            "SELECT id, name FROM companies WHERE LOWER(name) LIKE ? ORDER BY name;",
            (kw,),
        ).fetchall()
    return [(int(r[0]), str(r[1])) for r in rows]


# --- 2. Accounts ------------------------------------------------------------

def get_accounts_for_company(company_id: int) -> List[Tuple[int, str]]:
    """Given a `company_id`, return all accounts it maintains.
    Each result is `(account_id, account_name)`.
    """
    with _conn() as con:
        rows = con.execute(
            """
            SELECT id, account_name
            FROM   accounts
            WHERE  company_id = ?
            ORDER  BY account_name;
            """,
            (company_id,),
        ).fetchall()
    return [(int(r[0]), str(r[1])) for r in rows]


def filter_accounts_by_type(accounts: List[Tuple[int, str]], account_keyword: str) -> List[Tuple[int, str]]:
    """Utility to keep only the accounts whose `account_name` includes the
    supplied keyword (case-insensitive).
    """
    return [acc for acc in accounts if account_keyword.lower() in acc[1].lower()]


# --- 3. Balances ------------------------------------------------------------

def get_balances_for_account(account_id: int, start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Fetch yearly balances (in thousands) for *one* account between the two
    inclusive years.  The return value is a list of `(year, amount)` tuples.
    Negative amounts represent payables.
    """
    if start_year > end_year:
        raise ValueError("start_year cannot exceed end_year")

    with _conn() as con:
        rows = con.execute(
            """
            SELECT y.year, b.amount_thousands
            FROM   balances b
            JOIN   years    y ON y.id = b.year_id
            WHERE  b.account_id = ?
              AND  y.year BETWEEN ? AND ?
            ORDER  BY y.year ASC;
            """,
            (account_id, start_year, end_year),
        ).fetchall()
    return [(int(r[0]), int(r[1])) for r in rows]


# --- 4. Helper arithmetic & filters ----------------------------------------

def filter_payables(balances: List[Tuple[int, int]]) -> List[int]:
    """Keep only *payable* amounts (i.e., negative figures) and return their
    absolute values so they can be summed cleanly.
    """
    return [abs(amount) for _yr, amount in balances if amount < 0]


def sum_amounts(values: List[int]) -> int:
    """Simple numerical sum.  Provided as a tool so the agent does not have to
    perform arithmetic in-prompt.
    """
    return sum(values)


# ---------------------------------------------------------------------------
# Decoy / distracting tools (not necessary for the correct answer) ----------
# ---------------------------------------------------------------------------

def get_credit_facility_limits(company_id: int) -> List[Tuple[str, int]]:
    """Return (facility_name, limit_millions) rows for the selected company.
    NOTE: this information is *not* required to solve the payables question,
    but might appear enticing because it references million-dollar figures.
    """
    # Fake data hard-coded solely for noise.
    fake_limits = {
        1: [("Main revolver", 150), ("Short-term LOC", 20)],
        2: [("Bridge loan", 75)],
    }
    return fake_limits.get(company_id, [])


def list_all_account_types() -> List[str]:
    """Return all distinct account types present in the DB.  Purely cosmetic."""
    with _conn() as con:
        rows = con.execute("SELECT DISTINCT account_name FROM accounts ORDER BY account_name;").fetchall()
    return [str(r[0]) for r in rows]
