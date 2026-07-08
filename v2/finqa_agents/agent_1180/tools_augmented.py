import os
import sqlite3
from typing import List, Optional

"""
-------------------------------------------------------------------------------
 tools_augmented.py
-------------------------------------------------------------------------------
A richer toolset that leverages the augmented SQLite database created by
`synthetic_db_generator_augmented.py`.  Only a subset of the tools is required
for computing the final answer; the remainder exist to enlarge the search space
and to emulate a more realistic corporate‐finance knowledge base.

IMPORTANT:  Agents should **not** access the database directly.  These helper
functions form the only sanctioned interface.
"""

# Location of the SQLite database – can be overridden at runtime via env-var.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB, raising if absent."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found.  Ensure the synthetic DB has "
            "been generated before calling the tools."
        )
    # Using default mode=rw is fine – the agent is not allowed to mutate data.
    return sqlite3.connect(DB_PATH)


def _fetch_single_value(query: str, params: tuple = ()) -> Optional[float]:
    """Utility: execute *query* and return the first column of the first row."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _fetch_all_rows(query: str, params: tuple = ()) -> List[tuple]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Core commitment-related tools (useful for the task)
# ---------------------------------------------------------------------------

def list_all_commitment_categories() -> List[str]:
    """
    Return a list of all commitment categories present in the database.

    Example return value
    --------------------
    ["operating leases", "capital leases", "long-term debt", ... ]
    """
    rows = _fetch_all_rows("SELECT DISTINCT category FROM commitment_details ORDER BY category;")
    return [r[0] for r in rows]


def get_commitment_amount(category: str, year: str) -> float:
    """
    Fetch the dollar amount (in millions) for a *specific* commitment category
    and fiscal-year bucket.

    Parameters
    ----------
    category : str
        One of the values returned by `list_all_commitment_categories()`.
    year : str
        Fiscal year bucket – e.g. "2015", "2016", …, "2019", or "thereafter".

    Returns
    -------
    float
        Contracted dollar amount in millions.  If the (category, year) pair is
        absent, 0.0 is returned (because some categories have no obligations in
        certain years).
    """
    value = _fetch_single_value(
        """
        SELECT amount_millions
          FROM commitment_details
         WHERE category   = ?
           AND fiscal_year = ?;
        """,
        (category, year),
    )
    # When no specific row exists, treat it as a zero-dollar obligation.
    return 0.0 if value is None else float(value)


def get_grand_total_commitments() -> float:
    """
    Return the grand total (in millions) of *all* contractual commitments across
    every year bucket and every category.
    """
    value = _fetch_single_value(
        "SELECT grand_total_millions FROM commitment_grand_total WHERE id = 1;"
    )
    if value is None:
        raise RuntimeError("Grand total row missing from database.")
    return float(value)

# ---------------------------------------------------------------------------
# Convenience helpers (may make the task shorter – potential distractors)
# ---------------------------------------------------------------------------

def get_yearly_total(year: str) -> float:
    """
    Retrieve the *aggregate* commitment amount for a given fiscal-year bucket,
    summed across *all* categories.
    """
    value = _fetch_single_value(
        "SELECT total_millions FROM commitment_year_totals WHERE fiscal_year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"Year '{year}' not found in commitment_year_totals table.")
    return float(value)

# ---------------------------------------------------------------------------
# Distractor tools – unrelated to answering the specific question
# ---------------------------------------------------------------------------

def get_credit_rating(agency: str, term: str = "long") -> str:
    """
    Return the credit rating assigned by a specified rating agency.

    Parameters
    ----------
    agency : str
        Rating agency name (e.g. "Standard & Poor's", "Moody's").
    term : {"long", "short"}
        Whether to fetch the long-term or short-term rating symbol.
    """
    column = "rating_long_term" if term == "long" else "rating_short_term"
    rating = _fetch_single_value(
        f"SELECT {column} FROM credit_ratings WHERE agency = ? LIMIT 1;",
        (agency,),
    )
    if rating is None:
        raise ValueError(f"No rating found for agency '{agency}'.")
    return str(rating)


def get_liquidity_component(component: str) -> float:
    """
    Return the dollar amount (in millions) associated with a liquidity component
    such as "cash", "cash_equivalents", or "short_term_investments".
    """
    value = _fetch_single_value(
        "SELECT amount_millions FROM liquidity_breakdown WHERE source = ? LIMIT 1;",
        (component,),
    )
    if value is None:
        raise ValueError(f"Component '{component}' not found in liquidity_breakdown table.")
    return float(value)

# ---------------------------------------------------------------------------
# __all__ for explicit export control
# ---------------------------------------------------------------------------

__all__ = [
    # Core tools
    "list_all_commitment_categories",
    "get_commitment_amount",
    "get_grand_total_commitments",
    # Convenience
    "get_yearly_total",
    # Distractors
    "get_credit_rating",
    "get_liquidity_component",
]