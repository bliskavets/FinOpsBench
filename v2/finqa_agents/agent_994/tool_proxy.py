from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in ``tools_augmented.py`` as
*smolagents* compatible callable tools.  Each wrapper *must* have a complete
Google-style docstring so that **smolagents** can build an OpenAPI/JSON schema
from the type hints and docstrings.  The ``agent_runner.py`` script will simply
import the list ``TOOLS`` defined below and pass it to a ``ToolCallingAgent``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic – imported from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_index_id,
    get_yearly_value_for_company,
    get_yearly_value_for_index,
    calculate_roi,
    list_companies_by_sector,
    get_company_profile,
    average_index_value_over_period,
)

# ---------------------------------------------------------------------------
# Thin wrappers – add JSON-schema metadata for the LLM
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier (primary-key) of a company.

    Args:
        company_name: Full legal name of the company (case-insensitive).

    Returns:
        Integer ID of the company stored in the database.
    """

    return get_company_id(company_name)


@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Return the internal identifier of a market index.

    Args:
        index_name: Name of the market index (case-insensitive).

    Returns:
        Integer ID of the market index stored in the database.
    """

    return get_index_id(index_name)


@_make_tool
def get_yearly_value_for_company_tool(company_id: int, year: int) -> float:
    """Retrieve the $100-indexed performance value for a company in a given year.

    Args:
        company_id: Internal ID of the company.
        year: Calendar year of interest (e.g., ``2017``).

    Returns:
        Indexed value (float) that represents how much a USD 100 investment
        would be worth at *year*-end for the specified company.
    """

    return get_yearly_value_for_company(company_id, year)


@_make_tool
def get_yearly_value_for_index_tool(index_id: int, year: int) -> float:
    """Retrieve the $100-indexed performance value for a market index in a year.

    Args:
        index_id: Internal ID of the market index.
        year: Calendar year of interest.

    Returns:
        Indexed value (float) for the specified market index and year.
    """

    return get_yearly_value_for_index(index_id, year)


@_make_tool
def calculate_roi_tool(initial_value: float, final_value: float) -> float:
    """Calculate the return-on-investment (ROI) percentage.

    Args:
        initial_value: Indexed value at the time of purchase.
        final_value: Indexed value at the time of sale.

    Returns:
        ROI expressed as a percentage, e.g., ``268.0`` means 268 %.
    """

    return calculate_roi(initial_value, final_value)


# --------------------------- Supplementary tools ---------------------------

@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """List all companies operating within a specified business sector.

    Args:
        sector: Name of the sector to filter by (case-insensitive), for
            example ``"Health Care"``.

    Returns:
        A list of company names that belong to *sector*.
    """

    return list_companies_by_sector(sector)


@_make_tool
def get_company_profile_tool(company_id: int) -> Tuple[str, str, str]:
    """Return basic profile information for a company.

    Args:
        company_id: Internal identifier of the company whose profile is
            requested.

    Returns:
        A tuple ``(name, sector, country)`` describing the company.
    """

    return get_company_profile(company_id)


@_make_tool
def average_index_value_over_period_tool(
    entity_type: str,
    entity_id: int,
    start_year: int,
    end_year: int,
) -> float:
    """Compute the arithmetic mean indexed value for an entity across years.

    Args:
        entity_type: Either ``"company"`` or ``"index"``.
        entity_id:   Internal ID of the entity.
        start_year:  First calendar year in the range (inclusive).
        end_year:    Last calendar year in the range (inclusive).

    Returns:
        The average of the indexed values over the specified period.
    """

    return average_index_value_over_period(entity_type, entity_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    get_index_id_tool,
    get_yearly_value_for_company_tool,
    get_yearly_value_for_index_tool,
    calculate_roi_tool,
    list_companies_by_sector_tool,
    get_company_profile_tool,
    average_index_value_over_period_tool,
]
