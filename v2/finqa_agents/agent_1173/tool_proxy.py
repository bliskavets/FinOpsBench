from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
Tools.  Each wrapper function is decorated with ``@_make_tool`` which converts
it into a ``Tool`` instance that the agent can call.  All docstrings follow the
*Google* style expected by **smolagents**, i.e. every parameter listed under an
``Args:`` block so that JSON-schema generation succeeds.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_business_units,
    get_business_unit_id,
    list_fiscal_years_for_unit,
    get_quarterly_revenues,
    compute_annual_revenue,
    get_quarterly_revenue_for_all_units,
)

###############################################################################
# Wrapper functions – now with Google-style docstrings                       #
###############################################################################


@_make_tool
def list_all_business_units_tool() -> List[str]:
    """Return the names of every business unit stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of business-unit names.
    """

    return list_all_business_units()


@_make_tool
def get_business_unit_id_tool(business_unit_name: str) -> int:
    """Resolve a business-unit name to its internal surrogate key.

    Args:
        business_unit_name (str): Human-readable name, e.g. "Treasury Services".

    Returns:
        int: Primary-key identifier for the requested business unit.
    """

    return get_business_unit_id(business_unit_name)


@_make_tool
def list_fiscal_years_for_unit_tool(business_unit_id: int) -> List[int]:
    """List fiscal years that contain revenue data for a given business unit.

    Args:
        business_unit_id (int): Identifier obtained via
            ``get_business_unit_id_tool``.

    Returns:
        List[int]: Sorted list of fiscal years available, e.g. ``[2001, 2002, 2003]``.
    """

    return list_fiscal_years_for_unit(business_unit_id)


@_make_tool
def get_quarterly_revenues_tool(business_unit_id: int, fiscal_year: int) -> Dict[int, float]:
    """Retrieve quarterly revenues for one business unit and fiscal year.

    Args:
        business_unit_id (int): Surrogate key of the business unit.
        fiscal_year (int): Four-digit fiscal year, e.g. 2003.

    Returns:
        Dict[int, float]: Mapping ``{quarter (1-4): revenue_in_millions}``.
    """

    return get_quarterly_revenues(business_unit_id, fiscal_year)


@_make_tool
def compute_annual_revenue_tool(business_unit_id: int, fiscal_year: int) -> float:
    """Compute the total annual revenue for a business unit.

    Args:
        business_unit_id (int): Value from ``get_business_unit_id_tool``.
        fiscal_year (int): Four-digit year for which to aggregate revenue.

    Returns:
        float: Annual revenue expressed in millions of USD.
    """

    return compute_annual_revenue(business_unit_id, fiscal_year)


@_make_tool
def get_quarterly_revenue_for_all_units_tool(fiscal_year: int, fiscal_quarter: int) -> List[Tuple[str, float]]:
    """Return revenues for *all* business units for a specific quarter.

    Args:
        fiscal_year (int): Four-digit year, e.g. 2003.
        fiscal_quarter (int): Quarter index 1-4.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(business_unit_name, revenue_in_millions)``.
    """

    return get_quarterly_revenue_for_all_units(fiscal_year, fiscal_quarter)


# ---------------------------------------------------------------------------
# Export the list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_business_units_tool,
    get_business_unit_id_tool,
    list_fiscal_years_for_unit_tool,
    get_quarterly_revenues_tool,
    compute_annual_revenue_tool,
    get_quarterly_revenue_for_all_units_tool,
]
