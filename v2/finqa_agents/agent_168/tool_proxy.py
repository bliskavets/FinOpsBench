from __future__ import annotations

"""Proxy module that exposes the helper functions defined in
`tools_augmented.py` as *smolagents* tools.

The `agent_runner.py` script imports the list ``TOOLS`` defined below and
passes it to `smolagents.ToolCallingAgent`.  Each entry therefore **must** be
wrapped with the ``@smolagents.tools.tool`` decorator so that *smolagents* can
construct an OpenAI-function schema from the function signature and docstring.

👉  IMPORTANT: *smolagents* is very strict about docstrings – every *argument*
    appearing in the signature must be documented in an ``Args:`` section.
    Failing to do so causes a ``DocstringParsingException`` at import time.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool  # decorator that registers the tool

# ---------------------------------------------------------------------------
# Import the domain-specific logic from the original helper module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    get_amount_for_year_category,
    compute_ratio as _compute_ratio,  # avoid name clash with wrapper
    get_quarterly_sum,
    get_percentage_assumed_to_net,
    list_companies_by_domicile,
)

###############################################################################
#                            Tool wrapper functions                           #
###############################################################################

@_make_tool
def list_available_categories_tool(year: int) -> List[str]:
    """Return the premium categories stored for the provided *year*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).

    Returns:
        A list of category strings such as ``["direct", "ceded", "assumed", "net"]``.
    """
    return list_available_categories(year)


@_make_tool
def get_amount_for_year_category_tool(year: int, category: str) -> float:
    """Return the amount (in millions USD) for the given *year* and *category*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).
        category: Premium category name – one of ``"direct"``, ``"ceded"``,
            ``"assumed"`` or ``"net"`` (case-insensitive).

    Returns:
        Monetary amount as a float.
    """
    return get_amount_for_year_category(year, category)


@_make_tool
def compute_ratio_tool(numerator: Union[int, float], denominator: Union[int, float], precision: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *precision* decimal places.

    Args:
        numerator: The dividend – value to be divided.
        denominator: The divisor – value by which to divide ``numerator``.
        precision: Number of digits after the decimal point (default ``2``).

    Returns:
        The rounded ratio.
    """
    return _compute_ratio(numerator, denominator, precision)


# --------------------------- supplementary tools --------------------------- #

@_make_tool
def get_quarterly_sum_tool(year: int, category: str) -> float:
    """Return the total obtained by summing the four quarterly figures.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).
        category: Premium category name (e.g. ``"direct"``).

    Returns:
        The aggregated amount in millions of USD.
    """
    return get_quarterly_sum(year, category)


@_make_tool
def get_percentage_assumed_to_net_tool(year: int) -> str:
    """Retrieve the stored percentage of *assumed premiums* to *net premiums*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).

    Returns:
        A percentage string such as ``"25% ( 25 % )"``.
    """
    return get_percentage_assumed_to_net(year)


@_make_tool
def list_companies_by_domicile_tool(domicile: str) -> List[str]:
    """List the names of companies incorporated in the specified *domicile*.

    Args:
        domicile: Country or jurisdiction (e.g. ``"Bermuda"``).

    Returns:
        A list of company names.  This tool is irrelevant for the target task
        but is provided to increase complexity.
    """
    return list_companies_by_domicile(domicile)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_categories_tool,
    get_amount_for_year_category_tool,
    compute_ratio_tool,
    get_quarterly_sum_tool,
    get_percentage_assumed_to_net_tool,
    list_companies_by_domicile_tool,
]