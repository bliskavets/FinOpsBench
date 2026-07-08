from __future__ import annotations

"""tool_proxy.py

This module exposes the **exact same helper functions** located in
``tools_augmented.py`` as *smolagents*-compatible tools so that the
``agent_runner.py`` script can import them via the global ``TOOLS`` list.

Every wrapper simply forwards its arguments to the real implementation
while providing a Google-style docstring (required by *smolagents* for the
JSON-schema generation used during a tool-calling run).
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    list_dividend_events_for_year,
    quarter_from_date,
    compute_percentage_truncate,
    get_latest_dividend_amount,
    get_corporate_actions,
)

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def find_company_id_by_ticker_tool(ticker: str) -> int:  # noqa: D401
    """Return the internal *company_id* that corresponds to a stock ticker.

    Args:
        ticker: Stock-market ticker symbol (e.g., "XYZ").

    Returns:
        The integer primary-key used inside the database for that company.
    """
    return find_company_id_by_ticker(ticker)


@_make_tool
def list_dividend_events_for_year_tool(company_id: int, year: int) -> List[Dict]:  # noqa: D401
    """List every dividend that *company_id* declared during *year*.

    Args:
        company_id: The internal identifier obtained from
            ``find_company_id_by_ticker``.
        year: Calendar year to query (e.g., 2014).

    Returns:
        A list (sorted by declaration date) where each item is a dict with
        keys ``amount`` (float) and ``declaration_date`` (YYYY-MM-DD).
    """
    return list_dividend_events_for_year(company_id, year)


@_make_tool
def quarter_from_date_tool(date_iso: str) -> int:  # noqa: D401
    """Convert an ISO date string to its calendar quarter (1‒4).

    Args:
        date_iso: A date in the form ``YYYY-MM-DD``.

    Returns:
        1, 2, 3 or 4 dependent on the month contained in *date_iso*.
    """
    return quarter_from_date(date_iso)


@_make_tool
def compute_percentage_truncate_tool(numerator: float, denominator: float) -> str:  # noqa: D401
    """Compute *numerator* as a percentage of *denominator* (truncate decimals).

    Args:
        numerator: Value representing the *part* (e.g., Q4 dividend).
        denominator: Value representing the *whole* (e.g., Q1 dividend).

    Returns:
        A string percentage such as "158%" where any decimal fraction has
        been discarded.
    """
    return compute_percentage_truncate(numerator, denominator)


# ---------------------------------------------------------------------------
# Optional / distraction tools (fully functional but not required)
# ---------------------------------------------------------------------------

@_make_tool
def get_latest_dividend_amount_tool(company_id: int) -> float:  # noqa: D401
    """Fetch the most recent dividend amount declared by a company.

    Args:
        company_id: Database identifier of the company.

    Returns:
        Dividend amount (USD per share) for the most recently *declared*
        dividend.
    """
    return get_latest_dividend_amount(company_id)


@_make_tool
def get_corporate_actions_tool(company_id: int) -> List[Tuple[str, str, float | None]]:  # noqa: D401
    """Return corporate actions (buybacks, splits, etc.) for the company.

    Args:
        company_id: Internal company identifier.

    Returns:
        A list of tuples in the form ``(action_type, announcement_date,
        notional_amount)``.
    """
    return get_corporate_actions(company_id)

###############################################################################
# Public list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    find_company_id_by_ticker_tool,
    list_dividend_events_for_year_tool,
    quarter_from_date_tool,
    compute_percentage_truncate_tool,
    get_latest_dividend_amount_tool,
    get_corporate_actions_tool,
]
