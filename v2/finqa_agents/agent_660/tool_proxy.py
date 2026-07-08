from __future__ import annotations

"""tool_proxy.py
This module exposes the exact same collection of **public tools** that are
implemented in *tools_augmented.py*, but wraps every function with the
`@tool` decorator from *smolagents* so that HuggingFace's *smolagents* library
can discover and call them when running the agent found in *agent_runner.py*.

The wrapper layer adds only the docstrings that `smolagents` expects when
building the JSON schema – the business logic itself lives in
*tools_augmented.py* and is therefore reused verbatim.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions (the real implementation lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_tickers,
    list_all_calendar_years,
    get_company_id_from_ticker,
    get_year_id_from_calendar_year,
    get_share_repurchase_millions_by_ids,
    get_share_repurchase_millions,
    list_available_metrics,
    get_metric_value,
)

###############################################################################
# 1️⃣  Discovery tools
###############################################################################

@_make_tool
def list_all_company_tickers_tool() -> List[str]:
    """Return every ticker symbol present in the database (sorted A→Z).

    Returns:
        List[str]: Alphabetically-sorted list of ticker symbols, e.g.
        ["C", "GS", "JPM", …].
    """

    return list_all_company_tickers()


@_make_tool
def list_all_calendar_years_tool() -> List[int]:
    """Return every calendar year for which any data exist (descending).

    Returns:
        List[int]: Calendar years such as [2020, 2019, …].
    """

    return list_all_calendar_years()

###############################################################################
# 2️⃣  Key-resolution tools (ticker/year ➜ surrogate IDs)
###############################################################################

@_make_tool
def get_company_id_from_ticker_tool(ticker: str) -> int:
    """Convert a stock *ticker* (e.g. "GS") into its internal ``company_id``.

    Args:
        ticker (str): Stock-ticker symbol.

    Returns:
        int: Surrogate key used by the fact tables.
    """

    return get_company_id_from_ticker(ticker)


@_make_tool
def get_year_id_from_calendar_year_tool(year: int) -> int:
    """Convert a calendar *year* (e.g. 2016) into its internal ``year_id``.

    Args:
        year (int): Four-digit calendar year.

    Returns:
        int: Surrogate ``year_id`` from the date dimension table.
    """

    return get_year_id_from_calendar_year(year)

###############################################################################
# 3️⃣  Fact-level tools
###############################################################################

@_make_tool
def get_share_repurchase_millions_by_ids_tool(company_id: int, year_id: int) -> float:
    """Return the number of common shares repurchased (millions) via IDs.

    Args:
        company_id (int): Foreign-key referencing ``dim_company``.
        year_id (int): Foreign-key referencing ``dim_year``.

    Returns:
        float: Shares repurchased, expressed in millions.
    """

    return get_share_repurchase_millions_by_ids(company_id, year_id)


@_make_tool
def get_share_repurchase_millions_tool(ticker: str, year: int) -> float:
    """Convenience wrapper: *ticker* + *year* → repurchase (millions).

    Args:
        ticker (str): Stock-ticker symbol, e.g. "GS".
        year (int): Calendar year, e.g. 2014.

    Returns:
        float: Shares repurchased in millions.
    """

    return get_share_repurchase_millions(ticker, year)

###############################################################################
# 4️⃣  Extra / distraction tools
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the names of all financial KPI metrics (mostly distraction).

    Returns:
        List[str]: Metric names such as ["Net Interest Margin", …].
    """

    return list_available_metrics()


@_make_tool
def get_metric_value_tool(ticker: str, year: int, metric_name: str) -> float:
    """Fetch a KPI value stored in the database – **not** needed for the task.

    Args:
        ticker (str): Stock-ticker symbol.
        year (int): Calendar year.
        metric_name (str): Metric name exactly as returned by
            ``list_available_metrics_tool``.

    Returns:
        float: The KPI figure (units vary by metric).
    """

    return get_metric_value(ticker, year, metric_name)

###############################################################################
# 5️⃣  Public list of tool objects expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_company_tickers_tool,
    list_all_calendar_years_tool,
    get_company_id_from_ticker_tool,
    get_year_id_from_calendar_year_tool,
    get_share_repurchase_millions_by_ids_tool,
    get_share_repurchase_millions_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
]
