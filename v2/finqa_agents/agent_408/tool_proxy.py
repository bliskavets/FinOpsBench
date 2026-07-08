from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers from *tools_augmented.py* as smolagents-compatible tools so
that *agent_runner.py* can import a single list called **TOOLS**.

Every wrapper must have a fully-specified docstring (arguments + return value)
so that *smolagents* can build a JSON schema for the tool.  Missing parameter
explanations will raise `DocstringParsingException`, hence the elaborate
Google-style docstrings below.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    search_companies,
    get_total_debt,
    calculate_percentage_change,
    average_total_debt_across_companies,
    list_top_debt_companies,
)

###############################################################################
# Core tools – directly useful for answering the target question
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the **names** of every company stored in the database.

    Args:
    Returns:
        A list containing the company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def search_companies_tool(substring: str) -> List[str]:
    """Search for company names that contain *substring* (case-insensitive).

    Args:
        substring: Portion of the company name to search for.  Matching is
            case-insensitive and can occur anywhere within the name.
    Returns:
        A list with the matching company names sorted alphabetically.  Empty if
        nothing matches.
    """

    return search_companies(substring)


@_make_tool
def get_total_debt_tool(company_name: str, year: int) -> Optional[float]:
    """Return *total debt* (millions USD) for the supplied company & year.

    Args:
        company_name: The exact company name as returned by
            `list_companies_tool` or `search_companies_tool`.
        year: Fiscal year (e.g., 2013).
    Returns:
        The total-debt amount expressed in millions of USD, or **None** if the
        (company, year) pair is absent from the database.
    """

    return get_total_debt(company_name, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Starting numeric value.
        new_value: Ending numeric value.
    Returns:
        Percentage change expressed as a float (positive for an increase,
        negative for a decrease).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal reasoning path
###############################################################################


@_make_tool
def average_total_debt_across_companies_tool(year: int) -> Optional[float]:
    """Return the *average* total debt across **all** companies for *year*.

    Args:
        year: Fiscal year (e.g., 2014).
    Returns:
        Mean total-debt figure in millions USD, or **None** when no data exists
        for the given year.
    """

    return average_total_debt_across_companies(year)


@_make_tool
def list_top_debt_companies_tool(year: int, top_n: int = 3) -> List[Tuple[str, float]]:
    """List the *top-N* companies ranked by total debt for the specified year.

    Args:
        year: Fiscal year to evaluate.
        top_n: Number of companies to return (default = 3).
    Returns:
        A list of tuples ``(company_name, total_debt_millions)`` ordered by debt
        descending.
    """

    return list_top_debt_companies(year, top_n)

###############################################################################
# Public export
###############################################################################

TOOLS = [
    list_companies_tool,
    search_companies_tool,
    get_total_debt_tool,
    calculate_percentage_change_tool,
    average_total_debt_across_companies_tool,  # decoy
    list_top_debt_companies_tool,              # decoy
]
