"""tools_augmented.py – Tool layer for the *augmented* synthetic DB
-------------------------------------------------------------------
These abstractions purposely expose PMI-specific information only in
*small, discrete* pieces so that an agent needs several hops to obtain
all data needed for the final answer.

Each function is documented in plain English – this is exactly what the
agent will read in its tool catalogue.  No raw SQL is exposed.
"""

from typing import List, Tuple, Optional
import sqlite3

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NOT exported to the toolset
# ---------------------------------------------------------------------------

def _fetchall(query: str, params=()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

def _fetchone(query: str, params=()) -> Optional[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# Publicly visible tools (add to __all__ when exporting)
# ---------------------------------------------------------------------------

__all__ = [
    "find_company_by_keyword",
    "get_exit_cost_payment_ids",
    "get_payment_year",
    "get_payment_amount",
    "list_companies",
    # some distractors
    "get_asset_impairment_for_year",
]

# 1. ------------------------------------------------------------------------

def find_company_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return all companies whose *name* contains the given keyword (case-insensitive).

    Each result is a tuple of (company_id, company_name).

    Example
    -------
    >>> find_company_by_keyword("morris")
    [(1, 'Philip Morris International')]
    """
    rows = _fetchall(
        "SELECT id, name FROM companies WHERE LOWER(name) LIKE ? ORDER BY name",
        (f"%{keyword.lower()}%",),
    )
    return [(row[0], row[1]) for row in rows]

# 2. ------------------------------------------------------------------------

def get_exit_cost_payment_ids(company_id: int, start_year: int, end_year: int) -> List[int]:
    """Return *payment record IDs* for a company between the two years (inclusive).

    The IDs can subsequently be used with `get_payment_year` and
    `get_payment_amount` to drill down into individual attributes.
    """
    rows = _fetchall(
        """
        SELECT id FROM exit_cost_cash_payments
        WHERE company_id = ? AND year BETWEEN ? AND ?
        ORDER BY year
        """,
        (company_id, start_year, end_year),
    )
    return [row[0] for row in rows]

# 3. ------------------------------------------------------------------------

def get_payment_year(payment_id: int) -> int:
    """Given a *payment_id*, return the calendar year of that payment."""
    row = _fetchone(
        "SELECT year FROM exit_cost_cash_payments WHERE id = ?",
        (payment_id,),
    )
    return row[0] if row else None

# 4. ------------------------------------------------------------------------

def get_payment_amount(payment_id: int) -> int:
    """Given a *payment_id*, return the `amount_millions` (integer)."""
    row = _fetchone(
        "SELECT amount_millions FROM exit_cost_cash_payments WHERE id = ?",
        (payment_id,),
    )
    return row[0] if row else None

# 5. ------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the full, alphabetically sorted list of company names in the DB.

    Mainly useful for exploration and – in this environment – as a potential
    distractor for the agent.
    """
    rows = _fetchall("SELECT name FROM companies ORDER BY name")
    return [row[0] for row in rows]

# 6. (Distractor) -----------------------------------------------------------

def get_asset_impairment_for_year(company_id: int, year: int) -> int:
    """Return asset-impairment charges for a company/year pair (in millions).

    This figure is *NOT* required to solve the target question, but an
    unaware agent might call it thinking it is useful.  We expose it as an
    additional, perfectly valid yet irrelevant tool.
    """
    row = _fetchone(
        """
        SELECT amount_millions FROM asset_impairment_charges
        WHERE company_id = ? AND year = ?
        """,
        (company_id, year),
    )
    return row[0] if row else None
