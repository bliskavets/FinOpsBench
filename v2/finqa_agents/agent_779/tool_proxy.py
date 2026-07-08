from __future__ import annotations

"""tool_proxy.py – bridges the *raw helpers* in tools_augmented.py with
HuggingFace's **smolagents** tool-calling framework.

Every helper from tools_augmented.py is wrapped into a smolagents.Tool via the
@_make_tool decorator so that agent_runner.py can simply import the resulting
`TOOLS` list.
"""

from typing import List, Optional

# Domain helpers -------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_sector,
    is_index,
    get_all_quarterly_report_dates,
    get_cumulative_return,
    get_closing_price,
    get_dividend,
)

# smolagents -----------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# 1.  Thin wrappers with *fully-specified* docstrings
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return every company / index name stored in the synthetic database.

    Args:
        None
    Returns:
        A list of entity names (strings) sorted alphabetically.
    """

    return list_all_companies()


@_make_tool
def get_company_sector_tool(company_name: str) -> Optional[str]:
    """Return the sector name for a company or index.

    Args:
        company_name: Exact (case-insensitive) name of the entity.

    Returns:
        The sector name (e.g. "Medical Equipment") or ``None`` if the entity
        does not exist.
    """

    return get_company_sector(company_name)


@_make_tool
def is_index_tool(company_name: str) -> Optional[bool]:
    """Tell whether *company_name* represents a market index.

    Args:
        company_name: Full entity name (case-insensitive).

    Returns:
        • ``True``  – entity **is** an index.
        • ``False`` – entity is a regular company.
        • ``None``  – entity not found in the database.
    """

    return is_index(company_name)


@_make_tool
def get_all_quarterly_report_dates_tool(company_name: Optional[str] = None) -> List[str]:
    """Return quarter-end report dates that have cumulative-return data.

    Args:
        company_name: (optional) Restrict the search to a single entity. If
            omitted, dates for *all* entities are returned.

    Returns:
        An **unsorted** list of ISO-formatted dates (``YYYY-MM-DD``).
    """

    return get_all_quarterly_report_dates(company_name)


@_make_tool
def get_cumulative_return_tool(company_name: str, report_date: str) -> Optional[float]:
    """Fetch the cumulative total return for an entity on a given date.

    Args:
        company_name: Company or index name (case-insensitive).
        report_date:  ISO-formatted quarter-end date (``YYYY-MM-DD``).

    Returns:
        The cumulative total return (float) or ``None`` if absent.
    """

    return get_cumulative_return(company_name, report_date)


# ---------------------------------------------------------------------------
# *Noise* tools – included intentionally to mirror the full helper set
# ---------------------------------------------------------------------------

@_make_tool
def get_closing_price_tool(company_name: str, price_date: str) -> Optional[float]:
    """Return the *daily* closing price for a company / index.

    Args:
        company_name: Entity name (case-insensitive).
        price_date:   ISO-formatted calendar date (``YYYY-MM-DD``).

    Returns:
        Closing price as float, or ``None`` if no record exists.
    """

    return get_closing_price(company_name, price_date)


@_make_tool
def get_dividend_tool(company_name: str, dividend_date: str) -> Optional[float]:
    """Return the cash dividend paid on *dividend_date*.

    Args:
        company_name:  Entity name (case-insensitive).
        dividend_date: ISO date (``YYYY-MM-DD``) of the dividend.

    Returns:
        Dividend amount in USD (float) or ``None`` if absent.
    """

    return get_dividend(company_name, dividend_date)

###############################################################################
# 2.  Public export – list of Tool objects in the exact order requested
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_sector_tool,
    is_index_tool,
    get_all_quarterly_report_dates_tool,
    get_cumulative_return_tool,
    get_closing_price_tool,  # decoy
    get_dividend_tool,       # decoy
]
