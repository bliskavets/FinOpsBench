from __future__ import annotations

"""Proxy layer that exposes the helper functions implemented in
*tools_augmented.py* as **smolagents**-compatible tools.

Every callable tool must be decorated with `@smolagents.tools.tool` ‑ the
alias `_make_tool` is used for brevity.  The only responsibility of this file
is to wrap the underlying helpers with docstrings rich enough for
`smolagents` to auto-generate a JSON schema (it requires an explicit *Args*
section describing every parameter).
"""

from typing import Dict, List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_company,
    search_metric,
    get_statement_id,
    get_line_item_value,
    calculate_percentage_change,
    list_statement_types,
    get_metric_values_across_years,
    get_random_company_names,
)

# ---------------------------------------------------------------------------
# 1.  Core analytical tools
# ---------------------------------------------------------------------------

@_make_tool
def search_company_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return company identifiers whose name contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for in company names
                  (e.g. "NBCUniversal").

    Returns:
        A list of tuples ``(company_id, company_name)`` sorted by the database
        default collation.
    """
    return search_company(keyword)


@_make_tool
def search_metric_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return metric identifiers whose label contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for in metric names
                  (e.g. "Comprehensive income").

    Returns:
        A list of tuples ``(metric_id, metric_name)`` matching the search
        criterion.
    """
    return search_metric(keyword)


@_make_tool
def get_statement_id_tool(company_id: int, statement_type: str, year: int) -> Optional[int]:
    """Fetch the *statement_id* for a specific company / statement / year.

    Args:
        company_id: Integer identifier returned by ``search_company_tool``.
        statement_type: Exact statement label (e.g. "Comprehensive Income").
        year: Fiscal year of interest (e.g. ``2015``).

    Returns:
        The matching ``statement_id`` or ``None`` if no statement is found.
    """
    return get_statement_id(company_id, statement_type, year)


@_make_tool
def get_line_item_value_tool(statement_id: int, metric_id: int) -> Optional[float]:
    """Return the numeric value for *metric_id* inside a particular statement.

    Args:
        statement_id: Identifier produced by ``get_statement_id_tool``.
        metric_id: Identifier produced by ``search_metric_tool``.

    Returns:
        The value expressed in *millions* of USD, or ``None`` if the metric is
        not present in the selected statement.
    """
    return get_line_item_value(statement_id, metric_id)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, rounded: bool = True) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later-period amount.
        old_value: The earlier-period amount (must not be zero).
        rounded: When ``True`` (default) round to the nearest integer using
                  Python's built-in ``round``.

    Returns:
        The computed percentage change.  If *rounded* is ``True`` the return
        type is still ``float`` but will have an integer value (e.g. ``13.0``).
    """
    return calculate_percentage_change(new_value, old_value, rounded)

# ---------------------------------------------------------------------------
# 2.  Supplementary / distraction tools
# ---------------------------------------------------------------------------

@_make_tool
def list_statement_types_tool(company_id: int) -> List[str]:
    """List every unique statement type available for *company_id*.

    Args:
        company_id: Identifier of the company whose filings are being
                    inspected.

    Returns:
        A list of strings such as ``["Comprehensive Income", "Income Statement"]``.
    """
    return list_statement_types(company_id)


@_make_tool
def get_metric_values_across_years_tool(company_id: int, metric_keyword: str) -> Dict[int, float]:
    """Retrieve values for a metric matched by *metric_keyword* across years.

    Args:
        company_id: Identifier of the company.
        metric_keyword: Substring used to locate the metric name.

    Returns:
        A mapping ``{year: value_mm}`` for every year the metric is present.
    """
    return get_metric_values_across_years(company_id, metric_keyword)


@_make_tool
def get_random_company_names_tool(limit: int = 3) -> List[str]:
    """Return a random sample of company names (utility / distraction).

    Args:
        limit: Maximum number of names to return (default ``3``).

    Returns:
        A list of company names chosen uniformly at random from the database.
    """
    return get_random_company_names(limit)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    search_company_tool,
    search_metric_tool,
    get_statement_id_tool,
    get_line_item_value_tool,
    calculate_percentage_change_tool,
    list_statement_types_tool,
    get_metric_values_across_years_tool,
    get_random_company_names_tool,
]
