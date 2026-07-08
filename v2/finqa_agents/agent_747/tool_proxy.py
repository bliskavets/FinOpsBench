"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper layer from *tools_augmented.py* as **smolagents tools** so
that `agent_runner.py` can build a `ToolCallingAgent` that is able to call
those helpers.

For *each* helper that we want to expose we create a very thin wrapper
function and decorate it with `@smolagents.tools.tool`.  The decorator needs
a well-structured docstring containing an "Args:" (and optionally "Returns:")
section so that *smolagents* can auto-generate the JSON schema required for
function-calling.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    # Essential helpers
    get_company_id,
    get_index_base_date,
    get_year_end_index_value,
    calculate_percentage_change,
    # Distractor helpers (noise, but exposed for completeness)
    get_sector,
    list_companies_by_sector,
    get_monthly_average_close,
)

###############################################################################
# Essential tools                                                             #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal database *primary-key id* for a company.

    Args:
        company_name: Exact company name (case-insensitive),
            e.g. "LKQ Corporation".

    Returns:
        Integer id that uniquely identifies the company in the database.
    """

    return get_company_id(company_name)


@_make_tool
def get_index_base_date_tool(company_id: int) -> str:
    """Return the **base date** that normalises a company’s return series.

    Args:
        company_id: Integer id previously obtained via ``get_company_id_tool``.

    Returns:
        Date string in ISO format (YYYY-MM-DD) representing the base date.
    """

    return get_index_base_date(company_id)


@_make_tool
def get_year_end_index_value_tool(company_id: int, year: int) -> float:
    """Return the cumulative-return *index value* on 31-Dec-<year>.

    Args:
        company_id: Integer id of the company.
        year: Four-digit calendar year, e.g. ``2012``.

    Returns:
        Floating-point index value for 31-Dec-*year*.
    """

    return get_year_end_index_value(company_id, year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Calculate the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Numeric value at the beginning of the period.
        end_value: Numeric value at the end of the period.

    Returns:
        Percentage change expressed as a float, e.g. ``101.0`` means 101 %.
    """

    return calculate_percentage_change(start_value, end_value)

###############################################################################
# Distractor / nice-to-have tools                                            #
###############################################################################


@_make_tool
def get_sector_tool(company_name: str) -> str:
    """Return the GICS-style sector for a company (distractor function).

    Args:
        company_name: Name of the company.

    Returns:
        Sector name stored in the database, e.g. "Industrials".
    """

    return get_sector(company_name)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """List companies that belong to a given sector (distractor function).

    Args:
        sector: Sector to filter by (case-insensitive), e.g. "Technology".

    Returns:
        List of company names that are classified under *sector*.
    """

    return list_companies_by_sector(sector)


@_make_tool
def get_monthly_average_close_tool(company_name: str, year: int, month: int) -> float:
    """Average daily close price for a given month (distractor function).

    Args:
        company_name: Company of interest.
        year: Four-digit year, e.g. 2012.
        month: Month number in the range 1–12.

    Returns:
        Arithmetic mean of daily closing prices for the specified month.
    """

    return get_monthly_average_close(company_name, year, month)

###############################################################################
# Public export – the list imported by *agent_runner.py*                      #
###############################################################################

TOOLS = [
    # Core utilities
    get_company_id_tool,
    get_index_base_date_tool,
    get_year_end_index_value_tool,
    calculate_percentage_change_tool,
    # Extras (distractors)
    get_sector_tool,
    list_companies_by_sector_tool,
    get_monthly_average_close_tool,
]
