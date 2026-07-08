from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin adapter layer that exposes every domain-specific Python function in
``tools_augmented.py`` as a *smolagents*-compatible **tool**.  The
``agent_runner.py`` script simply imports ``TOOLS`` from this file and feeds
that list into the ``ToolCallingAgent`` constructor, so our job is only to
wrap each raw function with the ``@_make_tool`` decorator and export them.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helpers that actually talk to the SQLite finance database
# ---------------------------------------------------------------------------
from tools_augmented import (
    # core tools required for solving the task
    get_security_id_by_ticker,
    list_year_end_dates_for_security,
    get_year_end_value,
    compute_percent_change,
    # assorted extra / noise tools
    list_all_tickers,
    get_sector_of_security,
    list_indices,
    list_constituents_of_index,
    list_corporate_actions,
)

###############################################################################
# smolagents-ready wrappers                                                   #
#                                                                             #
# NOTE: The ``@_make_tool`` decorator turns an ordinary Python call‐able into  #
# a Pydantic model that *smolagents* can pass to the LLM.  The decorator reads #
# the signature and the Google-style "Args:" section of the docstring to build#
# the JSON schema that the OpenAI tool-calling format requires.               #
###############################################################################


@_make_tool
def get_security_id_by_ticker_tool(ticker: str) -> int:
    """Return the internal numeric identifier for a security ticker.

    Args:
        ticker: The equity ticker symbol (e.g. "DISCA").

    Returns:
        The primary-key *security_id* associated with ``ticker`` in the
        database.
    """

    return get_security_id_by_ticker(ticker)


@_make_tool
def list_year_end_dates_for_security_tool(security_id: int) -> List[str]:
    """List every recorded 31-December date for ``security_id``.

    Args:
        security_id: Numeric identifier obtained from
            ``get_security_id_by_ticker_tool``.

    Returns:
        Chronologically sorted ISO date strings, e.g. ["2008-12-31", …].
    """

    return list_year_end_dates_for_security(security_id)


@_make_tool
def get_year_end_value_tool(security_id: int, year: int) -> float:
    """Return the TSR index value at 31-Dec-``year`` for ``security_id``.

    Args:
        security_id: Numeric identifier of the security.
        year: Four-digit calendar year, e.g. ``2013``.

    Returns:
        Dollar value of the $100 investment on that date.
    """

    return get_year_end_value(security_id, year)


@_make_tool
def compute_percent_change_tool(start_value: float, end_value: float) -> float:
    """Compute percentage change from ``start_value`` to ``end_value``.

    Args:
        start_value: Initial numeric amount.
        end_value: Final numeric amount.

    Returns:
        Percentage change expressed on a 0–100 scale.
    """

    return compute_percent_change(start_value, end_value)


# ---------------------------------------------------------------------------
# Additional / exploratory tools (not strictly needed for the optimal answer)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_tickers_tool() -> List[str]:
    """Return every ticker present in the *securities* table.

    Args:
    Returns:
        Alphabetically sorted list of ticker symbols.
    """

    return list_all_tickers()


@_make_tool
def get_sector_of_security_tool(ticker: str) -> str:
    """Return the industry sector associated with ``ticker``.

    Args:
        ticker: Equity ticker symbol (case-insensitive).

    Returns:
        Sector label stored in the database (e.g. "Media").
    """

    return get_sector_of_security(ticker)


@_make_tool
def list_indices_tool() -> List[str]:
    """List all stock-index names defined in the database.

    Args:
    Returns:
        Index names such as "S&P 500" or "MEDIA INDEX".
    """

    return list_indices()


@_make_tool
def list_constituents_of_index_tool(index_name: str) -> List[str]:
    """Return the ticker symbols that are constituents of ``index_name``.

    Args:
        index_name: Exact index name as stored in the DB (case-sensitive).

    Returns:
        List of ticker symbols.
    """

    return list_constituents_of_index(index_name)


@_make_tool
def list_corporate_actions_tool(
    ticker: str, start_year: int = 2000, end_year: int = 2100
) -> List[Tuple[str, str]]:
    """List corporate actions for ``ticker`` within a year window.

    Args:
        ticker: Equity ticker symbol.
        start_year: Inclusive first year (default 2000).
        end_year: Inclusive last year (default 2100).

    Returns:
        A list of ``(action_date, action_type)`` tuples.
    """

    return list_corporate_actions(ticker, start_year, end_year)


# ---------------------------------------------------------------------------
# Public export: list of all tool callables                                   #
# ---------------------------------------------------------------------------

TOOLS = [
    # essential tools
    get_security_id_by_ticker_tool,
    list_year_end_dates_for_security_tool,
    get_year_end_value_tool,
    compute_percent_change_tool,
    # extras / noise
    list_all_tickers_tool,
    get_sector_of_security_tool,
    list_indices_tool,
    list_constituents_of_index_tool,
    list_corporate_actions_tool,
]
