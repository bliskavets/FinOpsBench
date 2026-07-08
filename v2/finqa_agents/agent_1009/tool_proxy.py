from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes a *TOOLS* list that contains the exact same set of
capabilities defined in ``tools_augmented.py`` but wrapped with
``@smolagents.tools.tool`` so that the `smolagents` runtime can discover the
JSON-serialisable signatures automatically.

IMPORTANT:  The *smolagents* library parses the docstrings of every wrapped
function to build an OpenAI-style JSON schema.  Therefore **every parameter**
must be documented in an ``Args:`` (or ``Returns:``) section.  Failure to do so
will raise a ``DocstringParsingException`` at import time.  The previous
version of this file omitted those descriptions – this revision fixes that
issue.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_investment_categories as _list_investment_categories,
    get_average_investment_balance as _get_average_investment_balance,
    get_period_end_investment_balance as _get_period_end_investment_balance,
    compute_ratio_rounded as _compute_ratio_rounded,
    get_interest_rate as _get_interest_rate,
    list_derivative_trade_ids as _list_derivative_trade_ids,
    get_trade_mtm as _get_trade_mtm,
)

################################################################################
# Core tools – required for solving the user’s task
################################################################################


@_make_tool
def list_investment_categories_tool() -> List[str]:
    """Return all investment *category* identifiers that exist in the database.

    Args:
        None
    Returns:
        List[str]: A list such as ``["AFS", "HTM", "TRADING", ...]``.
    """

    return _list_investment_categories()


@_make_tool
def get_average_investment_balance_tool(year: int, category: str) -> float:
    """Return the *average* balance (in millions) for the specified inputs.

    Args:
        year: Fiscal year of interest (e.g. ``2017``).
        category: Investment category identifier (e.g. ``"AFS"``).
    Returns:
        float: Average balance expressed in USD millions.
    """

    return _get_average_investment_balance(year, category)


@_make_tool
def get_period_end_investment_balance_tool(year: int, category: str) -> float:
    """Return the *period-end* balance (in millions) for the specified inputs.

    Args:
        year: Fiscal year of interest (e.g. ``2017``).
        category: Investment category identifier (e.g. ``"AFS"``).
    Returns:
        float: Period-end balance expressed in USD millions.
    """

    return _get_period_end_investment_balance(year, category)


@_make_tool
def compute_ratio_rounded_tool(numerator: float, denominator: float, decimals: int = 3) -> float:
    """Divide *numerator* by *denominator* and round the result.

    Args:
        numerator: Value that appears in the numerator of the ratio.
        denominator: Value that appears in the denominator of the ratio.
        decimals: Number of decimal places to round to. Default is ``3``.
    Returns:
        float: The rounded ratio.
    """

    return _compute_ratio_rounded(numerator, denominator, decimals)

################################################################################
# Supplementary / distraction tools – not needed for the optimal answer
################################################################################


@_make_tool
def get_interest_rate_tool(date: str, tenor: str) -> float:
    """Return the interest rate for a given curve date and tenor.

    Args:
        date: Curve date in ``YYYY-MM-DD`` format.
        tenor: Tenor string such as ``"5Y"``.
    Returns:
        float: Rate as a percentage (noise – generally irrelevant to the task).
    """

    return _get_interest_rate(date, tenor)


@_make_tool
def list_derivative_trade_ids_tool(limit: int = 10) -> List[str]:
    """Return up to *limit* derivative trade identifiers (purely as noise).

    Args:
        limit: Maximum number of trade IDs to return. Default is ``10``.
    Returns:
        List[str]: A list of derivative trade IDs.
    """

    return _list_derivative_trade_ids(limit)


@_make_tool
def get_trade_mtm_tool(trade_id: str) -> float:
    """Return the mark-to-market value for a given derivative trade.

    Args:
        trade_id: Unique identifier for the trade (e.g. ``"IRSWAP_007"``).
    Returns:
        float: MTM value in USD (noise – not required for the main problem).
    """

    return _get_trade_mtm(trade_id)

################################################################################
# Public registry consumed by `agent_runner.py`
################################################################################

TOOLS = [
    list_investment_categories_tool,
    get_average_investment_balance_tool,
    get_period_end_investment_balance_tool,
    compute_ratio_rounded_tool,
    get_interest_rate_tool,          # noise
    list_derivative_trade_ids_tool,  # noise
    get_trade_mtm_tool,              # noise
]
