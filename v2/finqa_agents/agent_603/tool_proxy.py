from __future__ import annotations

"""tool_proxy.py
=================
This module exposes a set of *smolagents* compliant tool functions that wrap
around the helpers defined in ``tools_augmented.py``.  The list is exported via
``TOOLS`` so that *agent_runner.py* can import it directly.

Each wrapper is decorated with ``@_make_tool`` which turns a plain Python
function into a *smolagents* ``Tool`` object, complete with a JSON schema that
is inferred from the signature and the docstring.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id_by_name,
    get_calendar_year_for_fiscal,
    get_company_cumulative_return,
    get_index_cumulative_return,
    list_all_company_names,
    list_available_calendar_years,
)

###############################################################################
# Core tools – required to solve the Snap-on percent-change task              #
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:  # noqa: D401
    """Return the database's internal ``company_id`` for *company_name*.

    Args:
        company_name: Human-readable company name (case-insensitive).

    Returns:
        Integer primary key that uniquely identifies the company in the DB.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def get_calendar_year_for_fiscal_tool(fiscal_year: int) -> int:  # noqa: D401
    """Translate a *fiscal* year into the *calendar* year that stores data.

    Args:
        fiscal_year: Fiscal year such as 2015 or 2016.

    Returns:
        Calendar year corresponding to *fiscal_year* according to the mapping
        used in the company's annual report.
    """

    return get_calendar_year_for_fiscal(fiscal_year)


@_make_tool
def get_company_cumulative_return_tool(company_id: int, calendar_year: int) -> float:  # noqa: D401,E501
    """Fetch a company's cumulative total shareholder return for one year.

    Args:
        company_id: Integer ID obtained via ``get_company_id_by_name``.
        calendar_year: Calendar year for which the return is requested.

    Returns:
        Cumulative return (float) for the given (company, calendar_year).
    """

    return get_company_cumulative_return(company_id, calendar_year)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution     #
###############################################################################


@_make_tool
def get_index_cumulative_return_tool(index_name: str, calendar_year: int) -> float:  # noqa: D401,E501
    """Return the cumulative TSR for a stock-market *index* and year.

    Args:
        index_name: Human-readable index name (e.g., "S&P 500").
        calendar_year: Calendar year of interest.

    Returns:
        Cumulative return of the specified index in the given year.
    """

    return get_index_cumulative_return(index_name, calendar_year)


@_make_tool
def list_all_company_names_tool() -> List[str]:  # noqa: D401
    """List all company names contained in the synthetic database.

    Returns:
        Alphabetically sorted list of company names.
    """

    return list_all_company_names()


@_make_tool
def list_available_calendar_years_tool() -> List[int]:  # noqa: D401
    """Return calendar years for which at least one data row exists.

    Returns:
        Sorted list of integer calendar years present in the DB.
    """

    return list_available_calendar_years()

###############################################################################
# Public export                                                             #
###############################################################################

TOOLS = [
    get_company_id_by_name_tool,
    get_calendar_year_for_fiscal_tool,
    get_company_cumulative_return_tool,
    get_index_cumulative_return_tool,
    list_all_company_names_tool,
    list_available_calendar_years_tool,
]
