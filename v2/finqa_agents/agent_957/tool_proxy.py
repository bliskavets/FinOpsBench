from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible tool wrappers for every public helper defined in
`tools_augmented.py`.  Each wrapper has a complete, Google-style docstring so
that *smolagents* can auto-derive a JSON schema for the function signature.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_company_sector,
    list_company_years,
    get_fiscal_year_id,
    list_metrics_for_year,
    get_metric_amount_millions,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Decorated tool wrappers – **each must have full docstring for smolagents**
# ---------------------------------------------------------------------------

@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the internal database id for a given company name.

    Args:
        company_name: Full legal company name (case-insensitive).

    Returns:
        Primary-key integer of the matching row in *companies* table.
    """
    return get_company_id(company_name)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the industry / sector in which the company operates.

    Args:
        company_name: Full legal company name (case-insensitive).

    Returns:
        Sector label such as "Utilities", "Technology", etc.
    """
    return get_company_sector(company_name)


@_make_tool
def list_company_years_tool(company_name: str) -> List[int]:
    """List every fiscal year stored for the specified company.

    Args:
        company_name: Company whose fiscal-year records should be listed.

    Returns:
        Sorted list of 4-digit fiscal years (e.g., ``[2001, 2002, 2003]``).
    """
    return list_company_years(company_name)


@_make_tool
def get_fiscal_year_id_tool(company_id: int, year: int) -> int:
    """Return the *fiscal_years.id* corresponding to (company_id, year).

    Args:
        company_id: Primary key from the *companies* table.
        year: Four-digit fiscal year (e.g., ``2003``).

    Returns:
        Primary-key integer of the matching row in *fiscal_years* table.
    """
    return get_fiscal_year_id(company_id, year)


@_make_tool
def list_metrics_for_year_tool(fiscal_year_id: int) -> List[str]:
    """List every metric name available for a fiscal-year record.

    Args:
        fiscal_year_id: Primary key of a row in *fiscal_years* table.

    Returns:
        List of metric names—e.g., ``["Net Income", "Net Revenue"]``.
    """
    return list_metrics_for_year(fiscal_year_id)


@_make_tool
def get_metric_amount_millions_tool(fiscal_year_id: int, metric_name: str) -> float:
    """Retrieve a metric value (in millions of USD) for the fiscal year.

    Args:
        fiscal_year_id: Primary key of a row in *fiscal_years* table.
        metric_name: Name of the metric to fetch (case-insensitive).

    Returns:
        Numeric amount in **millions** of U.S. dollars.
    """
    return get_metric_amount_millions(fiscal_year_id, metric_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> str:
    """Return *numerator / denominator* as a formatted percentage string.

    Args:
        numerator: Value representing the part.
        denominator: Value representing the whole.
        precision: Number of digits after the decimal point (default ``2``).

    Returns:
        Percentage string such as ``"3.79%"``.
    """
    return calculate_percentage(numerator, denominator, precision)


# ---------------------------------------------------------------------------
# Public list expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_company_id_tool,
    get_company_sector_tool,
    list_company_years_tool,
    get_fiscal_year_id_tool,
    list_metrics_for_year_tool,
    get_metric_amount_millions_tool,
    calculate_percentage_tool,
]
