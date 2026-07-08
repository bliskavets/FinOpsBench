"""tools_augmented.py
A richer set of abstractions that sit on top of the augmented financial
SQLite database created by `synthetic_db_generator_augmented.py`.
These tools purposely introduce a small layer of indirection so that an
agent must combine several of them (several “hops”) to obtain the final
answer.

Every public function in this file is a *tool* that can be invoked by an
agent.  Internal helpers are prefixed with an underscore and are NOT
intended to be exposed.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal-use helper utilities (NOT exported as tools)
# ---------------------------------------------------------------------------

def _query_list(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _query_single_value(query: str, params: tuple = ()) -> int:
    rows = _query_list(query, params)
    if not rows:
        raise ValueError("No rows returned for query: %s" % query)
    return int(rows[0][0])


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------


def list_all_gl_accounts(account_type: Optional[str] = None) -> List[str]:
    """Return all canonical GL account names.

    Args:
        account_type: Optional filter (e.g. "asset", "contra_asset").
    Returns:
        List of canonical account names (strings).
    """

    if account_type is None:
        rows = _query_list("SELECT name FROM accounts ORDER BY name")
    else:
        rows = _query_list(
            "SELECT name FROM accounts WHERE account_type = ? ORDER BY name",
            (account_type,),
        )
    return [r[0] for r in rows]


def get_aliases_for_account(account_name: str) -> List[str]:
    """Given a canonical account name, return all of its known aliases."""
    rows = _query_list(
        "SELECT alias FROM account_aliases a "
        "JOIN accounts ac ON ac.id = a.account_id "
        "WHERE ac.name = ? ORDER BY alias",
        (account_name,),
    )
    return [r[0] for r in rows]


def resolve_account_from_alias(alias: str) -> str:
    """Resolve an alias / abbreviation back to the canonical account name.

    Raises ValueError if the alias is unknown.
    """
    rows = _query_list(
        "SELECT ac.name FROM account_aliases aa "
        "JOIN accounts ac ON ac.id = aa.account_id "
        "WHERE aa.alias = ? LIMIT 1",
        (alias,),
    )
    if not rows:
        raise ValueError(f"Alias '{alias}' not found in the finance DB.")
    return rows[0][0]


def get_balance_for_year(account_name: str, fiscal_year: int) -> int:
    """Return the period-end balance for a given account and year."""
    rows = _query_list(
        "SELECT b.amount FROM balances b "
        "JOIN accounts ac ON ac.id = b.account_id "
        "WHERE ac.name = ? AND b.fiscal_year = ? LIMIT 1",
        (account_name, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"Balance for account '{account_name}' in {fiscal_year} not found."
        )
    return int(rows[0][0])


def compute_year_over_year_change(account_name: str, newer_year: int, older_year: int) -> int:
    """Compute |balance(newer)| − |balance(older)|.

    For contra-asset accounts (e.g., accumulated depreciation), this yields the
    period expense.
    """
    new_bal = get_balance_for_year(account_name, newer_year)
    old_bal = get_balance_for_year(account_name, older_year)
    return abs(new_bal) - abs(old_bal)


# ---------------------------------------------------------------------------
# Decoy / distraction utilities (still usable by the agent but not required)
# ---------------------------------------------------------------------------

def get_random_financial_glossary_term() -> str:
    """Return a random financial glossary term (irrelevant to the task)."""
    import random

    terms = [
        "EBITDA",
        "Weighted Average Cost of Capital",
        "Residual Income",
        "Return on Invested Capital",
        "Quick Ratio",
        "Current Ratio",
    ]
    return random.choice(terms)


def list_years_with_data(account_name: str) -> List[int]:
    """Return all fiscal years that have a stored balance for the supplied account."""
    rows = _query_list(
        "SELECT fiscal_year FROM balances b JOIN accounts ac ON ac.id = b.account_id "
        "WHERE ac.name = ? ORDER BY fiscal_year",
        (account_name,),
    )
    return [int(r[0]) for r in rows]
