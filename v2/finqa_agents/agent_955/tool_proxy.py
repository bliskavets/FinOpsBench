from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as
*smolagents* compatible tools.  The list ``TOOLS`` is imported by
``agent_runner.py`` and therefore **must** be fully defined at import time.
Each wrapper’s docstring needs to follow a Google-style format so that
*smolagents* can derive a JSON schema for the parameters.
"""

from typing import List  # only for type annotations

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers                                          
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_metrics,
    list_metrics_by_category,
    get_metric_value,
    get_industry_segment_operating_profit,
    calculate_percentage_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# 1️⃣  Thin wrappers – one per helper                                         
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of every company stored in the synthetic database."""

    return list_companies()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return the names of all financial metrics available in the database."""

    return list_metrics()


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """Return metric names that belong to a given *category*.

    Args:
        category: The metric category to filter on (e.g. "profitability").

    Returns:
        A list containing all metric names that fall under the requested
        category.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_metric_value_tool(company_name: str, metric_name: str, year: int) -> float:
    """Fetch a numeric value for the specified (company, metric, year).

    Args:
        company_name: Exact company name as stored in the database.
        metric_name:  Exact metric name as stored in the database.
        year:         Four-digit fiscal year (e.g. 2005).

    Returns:
        The requested value expressed in millions of USD.
    """

    return get_metric_value(company_name, metric_name, year)


@_make_tool
def get_industry_segment_operating_profit_tool(company_name: str, year: int) -> float:  # noqa: E501
    """Return *industry segment operating profits* for a company and year.

    Args:
        company_name: Exact company name.
        year:         Fiscal year.

    Returns:
        Industry-segment operating profit expressed in millions of USD.
    """

    return get_industry_segment_operating_profit(company_name, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Formula: ``((new_value – old_value) / old_value) * 100``.

    Args:
        new_value: The figure for the more recent period.
        old_value: The figure for the earlier period used as the base.

    Returns:
        Signed float representing the percentage change.  Positive values
        indicate growth, negative values indicate decline.
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, nearest: int = 1) -> str:
    """Round *value* to the nearest *nearest* and append a percent sign.

    Args:
        value:   Raw percentage value (e.g. 4.23).
        nearest: Round to the nearest *n* (default 1 → nearest integer).

    Returns:
        Human-readable string such as "4%" or "-7%".
    """

    return format_percentage(value, nearest)


# ---------------------------------------------------------------------------
# 2️⃣  Export list consumed by agent_runner.py                                 
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_metrics_tool,
    list_metrics_by_category_tool,
    get_metric_value_tool,
    get_industry_segment_operating_profit_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
]
