import sqlite3
from typing import List, Tuple, Optional

"""
Augmented Tools
===============
These are the higher-level abstractions that an LLM agent can invoke while
reasoning over the *augmented* synthetic_finance.db.  Direct, ad-hoc SQL
queries are *not* exposed; every DB interaction is funneled through vetted
helper functions so we keep the surface area controlled and interpretable.

The design purposefully breaks the retrieval path into multiple hops so that
an agent must compose several tools to arrive at the final answer:

1. Resolve the internal company identifier from a fuzzy company name.
2. Resolve the reporting-period identifier for a calendar year.
3. Fetch the translation-adjustment balance for (company, period).
4. Perform arithmetic to compute a ratio.

Along the way there are extra / distractor utilities (e.g. for revenues) that
an inattentive agent might pursue, increasing the task difficulty.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------


def _query_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run *query* with *params* and return the first row (or ``None``)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _query_all(query: str, params: Tuple = tuple()) -> List[Tuple]:
    """Return *all* rows for the given query/params combination."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Agent-facing tools
# ---------------------------------------------------------------------------


def find_company_id_by_name(name_snippet: str) -> int:
    """Return the *company_id* whose name contains *name_snippet* (case-insensitive).
    Raises if no matching company is found.
    """
    row = _query_one(
        "SELECT id FROM companies WHERE LOWER(name) LIKE LOWER(?) LIMIT 1;",
        (f"%{name_snippet}%",),
    )
    if row is None:
        raise ValueError(f"No company found containing: {name_snippet}")
    return row[0]


def list_available_years_for_company(company_id: int) -> List[int]:
    """Return all distinct calendar years for which *translation-adjustment* balances
    exist for the given *company_id*.
    """
    rows = _query_all(
        """
        SELECT DISTINCT rp.year
        FROM translation_adjustment_balances tab
        JOIN reporting_periods rp ON rp.id = tab.period_id
        WHERE tab.company_id = ?
        ORDER BY rp.year;
        """,
        (company_id,),
    )
    return [r[0] for r in rows]


def get_reporting_period_id(year: int, period_label: str = "December 31") -> int:
    """Translate *(year, period_label)* into the internal *period_id*."""
    row = _query_one(
        "SELECT id FROM reporting_periods WHERE year = ? AND period_label = ?;",
        (year, period_label),
    )
    if row is None:
        raise ValueError(f"Reporting period not found for year={year}, label={period_label}")
    return row[0]


def get_translation_adjustment_balance(company_id: int, period_id: int) -> float:
    """Return the cumulative translation-adjustment balance (in millions USD) for the
    specified *(company_id, period_id)* pair.
    """
    row = _query_one(
        """
        SELECT balance_millions
        FROM translation_adjustment_balances
        WHERE company_id = ? AND period_id = ?;
        """,
        (company_id, period_id),
    )
    if row is None:
        raise ValueError(
            f"No translation-adjustment balance for company_id={company_id}, period_id={period_id}"
        )
    return float(row[0])


def divide_and_round(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Divide *numerator* by *denominator* and round to *decimals* places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return round(numerator / denominator, decimals)

# ---------------------------------------------------------------------------
# Distractor utilities (may entice the agent, but are not needed for the task)
# ---------------------------------------------------------------------------


def get_revenue(company_id: int, period_id: int) -> float:
    """Return total revenue (millions) for a given company / period.  *Irrelevant* for
    the target question but present to add search space complexity.
    """
    row = _query_one(
        "SELECT revenue_millions FROM revenues WHERE company_id = ? AND period_id = ?;",
        (company_id, period_id),
    )
    if row is None:
        raise ValueError("No revenue found for specified keys.")
    return float(row[0])


__all__ = [
    # Main path tools
    "find_company_id_by_name",
    "list_available_years_for_company",
    "get_reporting_period_id",
    "get_translation_adjustment_balance",
    "divide_and_round",
    # Distractor
    "get_revenue",
]