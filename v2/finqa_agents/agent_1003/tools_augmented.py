"""tools_augmented.py

Extended set of tools that work on top of the *augmented* version of the
synthetic finance database (created by `synthetic_db_generator_augmented.py`).
The API surface is intentionally richer than in `tools.py` – a larger number
of overlapping helpers should enlarge the search space for an autonomous
agent.

All public functions are *pure* helpers that execute one narrowly-scoped query
or deterministic calculation.  They never expose raw SQL to the caller.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Union

###############################################################################
# Internal helpers                                                           #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

_Row = Tuple[Union[str, float], ...]

def _require_db() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB not found at '{_DB_PATH}'. Did you run the generator?"
        )


def _fetch_one(query: str, params: Sequence[Union[str, int, float]]) -> Optional[float]:
    """Run a SELECT that is expected to return at most one numeric column."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows: List[_Row] = cur.fetchall()

    if not rows:
        return None
    if len(rows) > 1:
        raise ValueError("Expected a single row – got %d" % len(rows))
    # first (and only) column must be numeric
    return float(rows[0][0])

###############################################################################
# Public – discovery helpers                                                 #
###############################################################################

def list_venture_types() -> List[str]:
    """Return unique venture_type values known to the DB (both summary tables)."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT venture_type FROM (
                SELECT venture_type FROM debt_summary
                UNION
                SELECT venture_type FROM company_debt_share
            ) ORDER BY venture_type
            """
        )
        return [row[0] for row in cur.fetchall()]


def list_debt_categories() -> List[str]:
    """Return the set of distinct debt categories present in the summary data."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT debt_category FROM (
                SELECT debt_category FROM debt_summary
                UNION
                SELECT debt_category FROM company_debt_share
            ) ORDER BY debt_category
            """
        )
        return [row[0] for row in cur.fetchall()]


def list_available_currencies(as_of_date: str, venture_type: str, debt_category: str) -> List[str]:
    """Return currency codes for which *total* debt figures exist for the given
    slice (date x venture_type x category).
    """
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT currency FROM debt_summary
            WHERE as_of_date = ? AND venture_type = ? AND debt_category = ?
            ORDER BY currency
            """,
            (as_of_date, venture_type, debt_category),
        )
        return [row[0] for row in cur.fetchall()]

###############################################################################
# Public – numeric fetchers                                                  #
###############################################################################

def get_total_debt_billion(
    venture_type: str,
    as_of_date: str,
    debt_category: str = "aggregate",
    currency: str = "USD",
) -> Optional[float]:
    """Fetch the *total* debt (in billions) for the requested slice.

    Example
    -------
    >>> get_total_debt_billion("unconsolidated", "2014-12-31")
    4.6
    """
    query = (
        "SELECT amount_billion FROM debt_summary "
        "WHERE as_of_date = ? AND venture_type = ? AND debt_category = ? AND currency = ?"
    )
    return _fetch_one(query, (as_of_date, venture_type, debt_category, currency))


def get_company_share_debt_billion(
    venture_type: str,
    as_of_date: str,
    debt_category: str = "aggregate",
    currency: str = "USD",
) -> Optional[float]:
    """Return the *company's* share of debt (in billions) for the same slice.

    Example
    -------
    >>> get_company_share_debt_billion("unconsolidated", "2014-12-31")
    1.8
    """
    query = (
        "SELECT amount_billion FROM company_debt_share "
        "WHERE as_of_date = ? AND venture_type = ? AND debt_category = ? AND currency = ?"
    )
    return _fetch_one(query, (as_of_date, venture_type, debt_category, currency))

###############################################################################
# Public – utility maths                                                     #
###############################################################################

def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return `numerator / denominator * 100` formatted with <decimals> decimals
    and a trailing percent sign, e.g. "39.1%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentages.")
    pct = round(numerator / denominator * 100, decimals)
    return f"{pct}%"

###############################################################################
# Public – (mostly) irrelevant helpers to distract an LLM                    #
###############################################################################

# Static, simplistic FX table (end-of-year spot rates)
_FX_TABLE = {
    ("2014-12-31", "CAD", "USD"): 0.86,
    ("2014-12-31", "EUR", "USD"): 1.21,
    ("2014-12-31", "USD", "CAD"): 1 / 0.86,
    ("2014-12-31", "USD", "EUR"): 1 / 1.21,
}


def convert_currency(amount: float, from_currency: str, to_currency: str, as_of_date: str) -> float:
    """Convert *amount* from *from_currency* to *to_currency* using a tiny static
    FX table.  If a rate is missing, a ValueError is raised.
    """
    try:
        rate = _FX_TABLE[(as_of_date, from_currency, to_currency)]
    except KeyError as exc:
        raise ValueError("FX rate not available for the requested pair/date.") from exc
    return round(amount * rate, 4)

###############################################################################
# Re-export public symbol list                                               #
###############################################################################

__all__ = [
    "list_venture_types",
    "list_debt_categories",
    "list_available_currencies",
    "get_total_debt_billion",
    "get_company_share_debt_billion",
    "calculate_percentage",
    "convert_currency",
]
