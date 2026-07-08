from __future__ import annotations

"""tool_proxy.py – expose helpers from tools_augmented.py as *smolagents* tools.
Each wrapper carries a Google-style docstring so that the `smolagents.tools.tool`
 decorator can successfully build the JSON schema that the agent runtime needs.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_companies,
    get_company_ticker,
    get_company_sector,
    list_companies_by_sector,
    list_price_dates,
    get_company_close_price,
    get_first_recorded_close_price,
    get_last_recorded_close_price,
    list_market_indexes,
    get_index_close_price,
    compute_percentage_return,
)

###############################################################################
# Thin wrapper functions – each decorated so *smolagents* recognises them     #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return all company names stored in the DB, sorted alphabetically.

    Returns:
        List[str]: Exact company names (A→Z).
    """

    return list_all_companies()


@_make_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Return the stock-ticker symbol for a company.

    Args:
        company_name (str): Exact company name stored in the database.

    Returns:
        str: Ticker symbol (e.g., "DLPH").
    """

    return get_company_ticker(company_name)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the sector/industry group to which a company belongs.

    Args:
        company_name (str): Exact company name.

    Returns:
        str: Sector label (e.g., "Automotive").
    """

    return get_company_sector(company_name)


@_make_tool
def list_companies_by_sector_tool(sector_name: str) -> List[str]:
    """List every company that belongs to a specified sector.

    Args:
        sector_name (str): Sector label such as "Automotive", "Healthcare", etc.

    Returns:
        List[str]: Company names within the sector.
    """

    return list_companies_by_sector(sector_name)


@_make_tool
def list_price_dates_tool(company_name: str) -> List[str]:
    """Return every date for which a closing price exists for a company.

    Args:
        company_name (str): Exact company name stored in the DB.

    Returns:
        List[str]: ISO-formatted dates (YYYY-MM-DD) sorted ascending.
    """

    return list_price_dates(company_name)


@_make_tool
def get_company_close_price_tool(company_name: str, iso_date: str) -> float:
    """Return the *close* price for a company on a specific date.

    Args:
        company_name (str): Exact company name.
        iso_date (str): Date in ISO format (YYYY-MM-DD).

    Returns:
        float: Closing price recorded on that date.
    """

    return get_company_close_price(company_name, iso_date)


@_make_tool
def get_first_recorded_close_price_tool(company_name: str) -> Tuple[str, float]:
    """Return the earliest close-price record for a company.

    Args:
        company_name (str): Exact company name.

    Returns:
        Tuple[str, float]: (date, close_price) of the first record.
    """

    return get_first_recorded_close_price(company_name)


@_make_tool
def get_last_recorded_close_price_tool(company_name: str) -> Tuple[str, float]:
    """Return the latest close-price record for a company.

    Args:
        company_name (str): Exact company name.

    Returns:
        Tuple[str, float]: (date, close_price) of the latest record.
    """

    return get_last_recorded_close_price(company_name)


@_make_tool
def list_market_indexes_tool() -> List[str]:
    """Return the names of all market indexes stored in the database.

    Returns:
        List[str]: Every index name present.
    """

    return list_market_indexes()


@_make_tool
def get_index_close_price_tool(index_name: str, iso_date: str) -> float:
    """Return the closing level for a market index on a given date.

    Args:
        index_name (str): Exact name of the market index.
        iso_date (str): Date in ISO format (YYYY-MM-DD).

    Returns:
        float: Closing level of the index on that date.
    """

    return get_index_close_price(index_name, iso_date)


@_make_tool
def compute_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage return between two numeric values.

    Args:
        initial_value (float): Starting value.
        final_value (float): Ending value.

    Returns:
        float: 100 × (final − initial) / initial.
    """

    return compute_percentage_return(initial_value, final_value)


###############################################################################
# Public toolbox – imported by agent_runner.py                                #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_ticker_tool,
    get_company_sector_tool,
    list_companies_by_sector_tool,
    list_price_dates_tool,
    get_company_close_price_tool,
    get_first_recorded_close_price_tool,
    get_last_recorded_close_price_tool,
    list_market_indexes_tool,
    get_index_close_price_tool,
    compute_percentage_return_tool,
]
