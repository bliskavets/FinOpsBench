"""
tools_augmented.py
-------------------
High-level helper functions ("tools") that an autonomous agent can invoke to
retrieve information from the augmented synthetic_finance.db created by
synthetic_db_generator_augmented.py.  Direct SQL access is *not* exposed; each
function returns well-scoped, processed data so that complex reasoning requires
multiple tool invocations.

Every tool contains a concise docstring that can be surfaced to the agent to
clarify the expected input arguments and return types.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Any

_DB_PATH: str = "synthetic_finance.db"  # default location produced by the generator

# ---------------------------------------------------------------------------
# Internal utilities (not exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

def _query_scalar(query: str, params: tuple[str | int] = ()) -> Any:
    """Run *query* that is expected to return a single cell and return that cell."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows: %s" % query)
        return row[0]


def _query_rows(query: str, params: tuple[str | int] = ()) -> List[tuple]:
    """Run *query* and return a list of rows (as tuples)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Tools exposed to the autonomous agent --------------------------------------
# ---------------------------------------------------------------------------


def list_available_fiscal_years(start_year: int | None = None, end_year: int | None = None) -> List[int]:
    """Return an ascending list of fiscal years for which *any* option-pricing data
    exists.  If *start_year* and/or *end_year* are provided, the list is limited
    accordingly (inclusive on both ends).
    """
    clauses = []
    params: List[int] = []
    if start_year is not None:
        clauses.append("fiscal_year >= ?")
        params.append(int(start_year))
    if end_year is not None:
        clauses.append("fiscal_year <= ?")
        params.append(int(end_year))

    where_sql = ""
    if clauses:
        where_sql = "WHERE " + " AND ".join(clauses)

    rows = _query_rows(f"SELECT fiscal_year FROM dimension_year {where_sql} ORDER BY fiscal_year ASC;", tuple(params))
    return [r[0] for r in rows]


def list_all_assumption_names() -> List[str]:
    """Return all assumption names that are stored for option-pricing (e.g.
    'expected_volatility', 'risk_free_rate', ...).
    """
    rows = _query_rows("SELECT name FROM dimension_assumption ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_option_assumption_value(fiscal_year: int, assumption_name: str) -> float:
    """Return the numeric value for a specific *assumption_name* (e.g.
    'expected_volatility') for the given *fiscal_year*.
    """
    # Resolve surrogate keys first (kept internal to enforce 2-hop reasoning).
    year_id = int(_query_scalar("SELECT year_id FROM dimension_year WHERE fiscal_year = ?;", (fiscal_year,)))
    assumption_id = int(_query_scalar("SELECT assumption_id FROM dimension_assumption WHERE name = ?;", (assumption_name,)))

    value = _query_scalar(
        """
        SELECT value FROM fact_option_pricing
        WHERE year_id = ? AND assumption_id = ?;
        """,
        (year_id, assumption_id),
    )
    return float(value)


def average_numbers(numbers: List[float]) -> float:
    """Return the arithmetic mean of the supplied list of *numbers* (must be non-empty)."""
    if not numbers:
        raise ValueError("average_numbers() received an empty list.")
    return sum(numbers) / len(numbers)


# ---------------------------------------------------------------------------
# Supplementary / distracting tools -----------------------------------------
# ---------------------------------------------------------------------------


def list_peer_company_volatilities(fiscal_year: int) -> List[Dict[str, float]]:
    """Return a list of dictionaries with 'peer' and 'volatility' keys that detail
    the historical volatility of peer companies for the supplied *fiscal_year*.
    This information is *not* required to answer the main question but may be
    useful for broader analyses.
    """
    rows = _query_rows(
        """
        SELECT peer_name, volatility_percent
        FROM company_peer_volatility
        WHERE fiscal_year = ?
        ORDER BY peer_name ASC;
        """,
        (fiscal_year,),
    )
    return [{"peer": r[0], "volatility": r[1]} for r in rows]


def get_macro_indicator_value(fiscal_year: int, indicator: str) -> float:
    """Return a macro-economic indicator value (e.g. 'GDP_GROWTH') for the specified
    year.  This API is *extraneous* to computing option-pricing assumptions and
    exists mainly to increase the action space for the agent.
    """
    return float(
        _query_scalar(
            """
            SELECT indicator_value FROM macro_rates
            WHERE fiscal_year = ? AND indicator = ?;
            """,
            (fiscal_year, indicator),
        )
    )


__all__ = [
    "list_available_fiscal_years",
    "list_all_assumption_names",
    "get_option_assumption_value",
    "average_numbers",
    # supplementary
    "list_peer_company_volatilities",
    "get_macro_indicator_value",
]