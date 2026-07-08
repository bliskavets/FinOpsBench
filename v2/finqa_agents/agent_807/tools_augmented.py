"""tools_augmented.py – Expanded toolset built atop the *augmented* synthetic
finance database (synthetic_finance.db).

The environment now contains several tables.  The *authoritative* data for
share-repurchase activity live in the table `share_repurchase_quarterly`.  The
`share_repurchase_summary` table exists as a *convenience* view but is known to
contain small rounding/aggregation errors, so it should be treated as
approximate.

The question of interest can still be answered by properly aggregating the
quarterly data for the requested fiscal year.

The tool catalogue below purposefully includes both essential and distracting
utilities – an agent must determine which combination yields the correct
answer.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

###############################################################################
# Internal helpers (NOT exposed to agents)                                    #
###############################################################################
_DB_PATH = Path("synthetic_finance.db").resolve()


def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple[Any, ...]]:
    """Run *query* and return *all* rows as a list of tuples."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Any:
    """Run *query* expecting a single scalar result and return it."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("No data returned for params %s" % (params,))
    return rows[0][0]

###############################################################################
# Tools available to the agent                                                #
###############################################################################

def list_repurchase_quarters(year: int) -> List[str]:
    """Return the list of fiscal quarters (e.g., ["Q1", "Q2", ...]) for which
    share-repurchase data exist in *year*.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT fiscal_quarter
          FROM share_repurchase_quarterly
         WHERE fiscal_year = ?
        ORDER BY fiscal_quarter COLLATE NOCASE
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_quarterly_repurchase_shares_thousand(year: int, quarter: str) -> float:
    """Return *thousands of shares* repurchased in *year*-*quarter*.

    Example:
        >>> get_quarterly_repurchase_shares_thousand(2019, "Q2")
        500.0   # = 0.50 million shares
    """
    value = _fetchone(
        """
        SELECT shares_thousand
          FROM share_repurchase_quarterly
         WHERE fiscal_year = ? AND fiscal_quarter = ?
        """,
        (year, quarter.upper()),
    )
    return float(value)


def get_quarterly_repurchase_cost_thousand(year: int, quarter: str) -> float:
    """Return *thousands of USD* spent on repurchases in *year*-*quarter*."""
    value = _fetchone(
        """
        SELECT cost_thousand
          FROM share_repurchase_quarterly
         WHERE fiscal_year = ? AND fiscal_quarter = ?
        """,
        (year, quarter.upper()),
    )
    return float(value)


def get_summary_repurchase_data(year: int) -> Dict[str, float]:
    """Return the *summary* (year-level) share-repurchase figures.

    Returns a dict with keys:
        {
            "shares_million": <float>,
            "cost_million":   <float>
        }

    Note: For some years (including 2019) the summary table may contain small
    rounding discrepancies relative to the detailed quarterly ledger.
    """
    row = _fetchall(
        """
        SELECT shares_million, cost_million
          FROM share_repurchase_summary
         WHERE fiscal_year = ?
        """,
        (year,),
    )
    if not row:
        raise ValueError(f"No summary data for fiscal year {year}.")
    shares_mil, cost_mil = row[0]
    return {"shares_million": float(shares_mil), "cost_million": float(cost_mil)}


def get_dividend_per_share(year: int, quarter: str) -> float:
    """Return the cash dividend per share declared for *year*-*quarter* (USD).

    This tool is **not** necessary for computing the average repurchase price
    but may be useful for broader financial analyses.
    """
    value = _fetchone(
        """
        SELECT dividend_per_share
          FROM dividend_history
         WHERE fiscal_year = ? AND fiscal_quarter = ?
        """,
        (year, quarter.upper()),
    )
    return float(value)

###############################################################################
# Public symbol table                                                         #
###############################################################################
__all__: List[str] = [
    "list_repurchase_quarters",
    "get_quarterly_repurchase_shares_thousand",
    "get_quarterly_repurchase_cost_thousand",
    "get_summary_repurchase_data",
    "get_dividend_per_share",
]