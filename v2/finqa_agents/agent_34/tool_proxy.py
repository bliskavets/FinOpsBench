from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the primitive helper functions from *tools_augmented.py* as
`smolagents` *tool* objects so that external code (e.g. ``agent_runner.py``)
can simply do

    from tool_proxy import TOOLS

and obtain a list of ready-to-use, JSON-schema-compliant tools.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw (undecorated) primitives from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_company_id_by_alias,
    list_metric_types_for_company,
    get_metric_value,
    calculate_percentage_growth,
    list_companies_by_sector,  # distractor – intentionally exposed
)

###############################################################################
# Each primitive is wrapped with @_make_tool.  The docstrings follow the       #
# conventions expected by *smolagents* so that a JSON schema can be generated. #
###############################################################################

@_make_tool
def get_company_id_by_name_tool(name: str) -> Optional[int]:
    """Return the *internal* numeric identifier of a company.

    Args:
        name: The **full legal company name** to search for (case-insensitive).

    Returns:
        The ``company_id`` if an exact match is found, otherwise ``None``.
    """

    return get_company_id_by_name(name)


@_make_tool
def get_company_id_by_alias_tool(alias: str) -> Optional[int]:
    """Return the numeric company identifier that corresponds to *alias*.

    Args:
        alias: A known marketing or short name of the company
            (comparison is case-insensitive).

    Returns:
        The ``company_id`` linked to the provided alias, or ``None`` if the
        alias is unknown in the database.
    """

    return get_company_id_by_alias(alias)


@_make_tool
def list_metric_types_for_company_tool(company_id: int) -> List[str]:
    """List all *metric types* available for a given company.

    Args:
        company_id: Numeric identifier of the company as returned by the
            identification tools.

    Returns:
        A sorted list of metric-type strings (e.g. ``["revenue", "stock_index"]``).
    """

    return list_metric_types_for_company(company_id)


@_make_tool
def get_metric_value_tool(
    company_id: int,
    year: int,
    metric_type: str = "stock_index",
) -> Optional[float]:
    """Retrieve a metric value for a specific company/year.

    Args:
        company_id: Internal numeric identifier of the company.
        year: Calendar year of interest (e.g. ``2014``).
        metric_type: Name of the metric to retrieve.  Defaults to
            ``"stock_index"``.

    Returns:
        The metric value as a ``float`` when present, otherwise ``None``.
    """

    return get_metric_value(company_id, year, metric_type)


@_make_tool
def calculate_percentage_growth_tool(
    old_value: float,
    new_value: float,
    decimals: int = 1,
) -> str:
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Starting numeric value.
        new_value: Ending numeric value.
        decimals: Number of decimal places to include in the formatted result.

    Returns:
        A percentage string formatted with the requested precision and a
        trailing percent sign, e.g. ``"11.8%"``.
    """

    return calculate_percentage_growth(old_value, new_value, decimals)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """Return names of companies that belong to *sector* (mainly distractor).

    Args:
        sector: Sector name to filter by (case-insensitive), e.g. ``"Technology"``.

    Returns:
        A list of company legal names that match the given sector.
    """

    return list_companies_by_sector(sector)


# ---------------------------------------------------------------------------
# Public list of all wrapped tools – this is what *agent_runner.py* imports.  #
# ---------------------------------------------------------------------------
TOOLS = [
    get_company_id_by_name_tool,
    get_company_id_by_alias_tool,
    list_metric_types_for_company_tool,
    get_metric_value_tool,
    calculate_percentage_growth_tool,
    list_companies_by_sector_tool,  # this one is a decoy but intentionally included
]

__all__ = ["TOOLS"]