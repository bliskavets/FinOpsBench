from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *actual* domain helpers from ``tools_augmented.py`` as
`@tool`‐decorated callables so that HuggingFace’s **smolagents** library can
pick them up automatically via ``agent_runner.py``.

The file mirrors, one-for-one, the public helpers that the synthetic
environment makes available:
    • list_companies
    • list_warranty_metric_names
    • get_metric_amount
    • calculate_percent_change
    • format_percentage

Each helper is wrapped with the ``@tool`` decorator under a new name ending
in ``_tool``.  Finally, all wrapped callables are gathered inside the global
``TOOLS`` list that ``agent_runner.py`` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_warranty_metric_names,
    get_metric_amount,
    calculate_percent_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Thin wrappers – turn plain Python functions into smolagents *tools*
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the SQLite database.

    Returns:
        Alphabetically sorted list of company names.
    """

    return list_companies()


@_make_tool
def list_warranty_metric_names_tool(company_name: str) -> List[str]:
    """List all *warranty* metric identifiers belonging to ``company_name``.

    Args:
        company_name: Exact company name (e.g. "Masco Corporation").

    Returns:
        Alphabetically sorted list of warranty-category metric names.
    """

    return list_warranty_metric_names(company_name)


@_make_tool
def get_metric_amount_tool(company_name: str, metric_name: str, year: int) -> float:
    """Retrieve the numeric *amount* for the given (company, metric, year).

    Args:
        company_name: Exact company name.
        metric_name:  Exact metric identifier (e.g. "accruals_for_warranties_issued").
        year:         Fiscal year (e.g. 2012).

    Returns:
        Amount as a floating-point number.
    """

    return get_metric_amount(company_name, metric_name, year)


@_make_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percent change from ``old_value`` to ``new_value``.

    Args:
        new_value: Value in the more recent period.
        old_value: Value in the earlier period (must be non-zero).

    Returns:
        Percentage change as a float (e.g. ``50.0`` for 50 %).
    """

    return calculate_percent_change(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percent value as a human-readable string.

    Args:
        value:    Numeric percentage (e.g. 12.5).
        decimals: Number of decimal places to keep when ``value`` is not an int.

    Returns:
        Formatted string with trailing percent sign (e.g. "12.5%" or "50%").
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Public toolbox exported for agent construction
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_warranty_metric_names_tool,
    get_metric_amount_tool,
    calculate_percent_change_tool,
    format_percentage_tool,
]
