from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in ``tools_augmented.py``
as *smolagents* compatible tools.  The list ``TOOLS`` is what
``agent_runner.py`` imports and feeds into ``ToolCallingAgent``.

When wrapping each underlying helper we must provide a docstring that the
*smolagents* library can parse in order to build an OpenAI-function JSON
schema.  Therefore every argument is explicitly documented under an **Args**
section and the return value under **Returns**.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_company_names,
    get_company_ticker,
    get_company_sector,
    get_fiscal_year_end_date,
    get_total_return_series_id,
    get_series_value_on,
    compute_percentage_return,
    get_latest_total_return_value,
)

###############################################################################
# Wrapper functions – each decorated so that smolagents recognises them as     #
# JSON-schema based *functions*                                               #
###############################################################################


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """Return an alphabetically sorted list containing every company name.

    Args:
        None

    Returns:
        List[str]: Company names ordered from A → Z.
    """

    return list_all_company_names()


@_make_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Look up the stock-ticker symbol for a given company name.

    Args:
        company_name (str): Exact company name as stored in the database,
            e.g. "Global Payments Inc.".

    Returns:
        str: Ticker symbol such as "GPN".
    """

    return get_company_ticker(company_name)


@_make_tool
def get_company_sector_tool(ticker: str) -> str:
    """Return the economic sector associated with a ticker symbol.

    Args:
        ticker (str): Equity ticker, e.g. "GPN".

    Returns:
        str: Sector name (mostly a distractor for this task).
    """

    return get_company_sector(ticker)


@_make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:
    """Generate the ISO-8601 date string for May 31 of a given year.

    Args:
        year (int): Calendar year, for example ``2002``.

    Returns:
        str: Date of the form "YYYY-05-31".
    """

    return get_fiscal_year_end_date(year)


@_make_tool
def get_total_return_series_id_tool(ticker_or_index_symbol: str) -> int:
    """Retrieve the unique identifier of a total-return time-series.

    Args:
        ticker_or_index_symbol (str): Company ticker (e.g. "GPN") or index
            symbol (e.g. "SPX").

    Returns:
        int: Primary-key of the series in the database.
    """

    return get_total_return_series_id(ticker_or_index_symbol)


@_make_tool
def get_series_value_on_tool(series_id: int, date: str) -> float:
    """Fetch the indexed value for a series observation on a specific date.

    Args:
        series_id (int): Identifier from ``get_total_return_series_id``.
        date (str): Exact ISO date (``YYYY-MM-DD``).

    Returns:
        float: Indexed level for that observation.
    """

    return get_series_value_on(series_id, date)


@_make_tool
def compute_percentage_return_tool(start_value: float, end_value: float) -> str:
    """Compute (end − start) / start as a percentage string.

    Args:
        start_value (float): Beginning value of the series.
        end_value (float): Ending value of the series.

    Returns:
        str: Percentage formatted with one decimal place and a trailing "%",
            for example "-5.8%".
    """

    return compute_percentage_return(start_value, end_value)


@_make_tool
def get_latest_total_return_value_tool(ticker: str) -> float:
    """Return the most recent total-return index level for a ticker.

    Args:
        ticker (str): Equity ticker symbol.

    Returns:
        float: Latest available indexed value.
    """

    return get_latest_total_return_value(ticker)


# ---------------------------------------------------------------------------
# The registry consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_company_names_tool,
    get_company_ticker_tool,
    get_company_sector_tool,
    get_fiscal_year_end_date_tool,
    get_total_return_series_id_tool,
    get_series_value_on_tool,
    compute_percentage_return_tool,
    get_latest_total_return_value_tool,
]
