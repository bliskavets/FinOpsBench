from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A *thin* proxy layer that exposes all callable utilities contained in
``tools_augmented.py`` to the HuggingFace *smolagents* runtime.

The runner script (``agent_runner.py``) simply imports the symbol ``TOOLS``
from this file and hands it to ``ToolCallingAgent``.  Consequently we have to:

1. Import the real business-logic functions from *tools_augmented.py*.
2. Wrap every one of them with ``@tool`` so that *smolagents* can auto-generate
   JSON-schemas for function calling.
3. Gather the decorated callables into the list ``TOOLS`` and export it.

The only subtlety: *smolagents* enforces that every tool’s docstring lists a
human-readable description **and** a description for *each* argument.  The
initial version of this file missed those explicit *Args* sections which
caused ``DocstringParsingException`` errors.  This revision fixes that by
adding properly formatted docstrings.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *actual* implementations                                          
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_company_identifier as _resolve_company_identifier,
    get_year_end_cumulative_return as _get_year_end_cumulative_return,
    calculate_percentage_return as _calculate_percentage_return,
    search_companies as _search_companies,
    list_year_end_cumulative_returns as _list_year_end_cumulative_returns,
    get_industry_companies as _get_industry_companies,
    get_daily_close as _get_daily_close,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – the docstrings strictly follow the pattern expected by
# *smolagents*: summary line, blank line, "Args:" block enumerating every
# parameter plus a "Returns:" block when relevant.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_company_identifier_tool(identifier: str) -> Optional[int]:
    """Translate a ticker / company name / alias into the internal *company_id*.

    Args:
        identifier: Free-form identifier such as a ticker (e.g. ``"BALL"``),
            the official company name (e.g. ``"Ball Corporation"``) or an
            alias (e.g. ``"Ball Corp."``).

    Returns:
        The numeric ``company_id`` when a match is found, otherwise ``None``.
    """
    return _resolve_company_identifier(identifier)


@_make_tool
def get_year_end_cumulative_return_tool(company_id: int, year: int) -> Optional[float]:
    """Return the cumulative $100-basis shareholder return on 31-Dec-*year*.

    Args:
        company_id: Internal identifier obtained from
            :pyfunc:`resolve_company_identifier_tool`.
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        The cumulative return value (e.g. ``170.70``) or ``None`` when missing.
    """
    return _get_year_end_cumulative_return(company_id, year)


@_make_tool
def calculate_percentage_return_tool(start_value: float, end_value: float) -> str:
    """Convert two cumulative figures into a rounded percentage string.

    Args:
        start_value: Cumulative value for the initial date (typically ``100``).
        end_value:   Cumulative value for the final date in the window.

    Returns:
        A human-readable percentage such as ``"171%"``.
    """
    return _calculate_percentage_return(start_value, end_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution  
# ---------------------------------------------------------------------------


@_make_tool
def search_companies_tool(keyword: str) -> List[Tuple[int, str, str]]:
    """Full-text search across tickers and company names.

    Args:
        keyword: Case-insensitive fragment to look for (e.g. ``"ball"``).

    Returns:
        A list of ``(company_id, ticker, name)`` tuples sorted by *name*.
    """
    return _search_companies(keyword)


@_make_tool
def list_year_end_cumulative_returns_tool(
    company_id: int, start_year: int, end_year: int
) -> List[Tuple[int, float]]:
    """Retrieve a series of year-end cumulative returns for a company.

    Args:
        company_id: Internal numeric identifier for the company.
        start_year: First fiscal year (inclusive).
        end_year:   Last fiscal year (inclusive).

    Returns:
        A list of ``(year, cumulative_return)`` tuples sorted by *year*.
    """
    return _list_year_end_cumulative_returns(company_id, start_year, end_year)


@_make_tool
def get_industry_companies_tool(industry_name: str) -> List[str]:
    """List all companies that belong to a given industry.

    Args:
        industry_name: Human-readable industry label (case insensitive).

    Returns:
        A list of official company names that fall under *industry_name*.
    """
    return _get_industry_companies(industry_name)


@_make_tool
def get_daily_close_tool(company_id: int, trade_date: str) -> Optional[float]:
    """Return the daily closing price for *company_id* on *trade_date*.

    Args:
        company_id: Internal numeric identifier of the company.
        trade_date: ISO-formatted date string ``YYYY-MM-DD``.

    Returns:
        The closing price as ``float`` or ``None`` if unavailable.
    """
    return _get_daily_close(company_id, trade_date)


# ---------------------------------------------------------------------------
# Public registry expected by *agent_runner.py*                               
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_company_identifier_tool,
    get_year_end_cumulative_return_tool,
    calculate_percentage_return_tool,
    search_companies_tool,
    list_year_end_cumulative_returns_tool,
    get_industry_companies_tool,
    get_daily_close_tool,
]

__all__ = ["TOOLS"]
