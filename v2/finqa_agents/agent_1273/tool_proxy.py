from __future__ import annotations

"""tool_proxy.py – Exposes the helper functions located in *tools_augmented.py*
so that they can be consumed by HuggingFace's *smolagents* framework.

The agent_runner.py script simply does::

    from tool_proxy import TOOLS

Hence this module must define a variable called **TOOLS** that contains a list
of callables already wrapped with smolagents' ``@tool`` decorator.

The smolagents JSON-schema generator is strict: every function must have both
explicit *parameter* annotations **and** a *return* type annotation.  A missing
return annotation triggers ``TypeHintParsingException`` – this was the cause
of the previous failure.  We therefore ensure that each wrapped function has a
simple, schema-friendly return type annotation (``list``, ``float``, ``str``,
``int``).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_purchase_periods,
    get_period_shares,
    add,
    percent_change,
    get_random_market_price,  # distractor
    count_active_espp_participants,  # distractor
)

###############################################################################
# Essential tools – required to solve the headline question                   #
###############################################################################


@_make_tool
def list_purchase_periods_tool(year: int) -> list:  # Return type now explicit
    """Return semi-annual employee share-purchase data for *year*.

    Args:
        year: Fiscal year to query (e.g. ``2008``).

    Returns:
        A list of tuples ``(period_id, shares_million)`` sorted by ``period_id``.
    """

    return list_purchase_periods(year)


@_make_tool
def get_period_shares_tool(year: int, period_id: int) -> float:
    """Return the number of shares (in millions) bought in one semi-annual period.

    Args:
        year: Fiscal year (e.g. ``2009``).
        period_id: Semi-annual period identifier (``1`` or ``2``).

    Returns:
        Shares purchased (millions) during that period.
    """

    return get_period_shares(year, period_id)


@_make_tool
def add_tool(values: List[float]) -> float:  # List[float] keeps schema happy
    """Add up all numeric *values*.

    Args:
        values: List of numbers to be summed.

    Returns:
        Arithmetic sum of the supplied values as ``float``.
    """

    return add(values)


@_make_tool
def percent_change_tool(new_value: float, old_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later (more recent) value.
        old_value: The earlier (baseline) value.

    Returns:
        String such as ``"56%"`` – rounded to the nearest whole percent.
    """

    return percent_change(new_value, old_value)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################


@_make_tool
def get_random_market_price_tool(sample_date: str) -> float:
    """Return an irrelevant closing share price for *sample_date*.

    Args:
        sample_date: ISO date string (YYYY-MM-DD).

    Returns:
        Closing price (USD) for that date from the distractor table.
    """

    return get_random_market_price(sample_date)


@_make_tool
def count_active_espp_participants_tool(country: Optional[str] = None) -> int:
    """Count active ESPP participants (decoy helper).

    Args:
        country: Optional two-letter country code (e.g. ``"US"``).  If omitted
            counts active participants across all countries.

    Returns:
        Number of active ESPP participants matching the optional filter.
    """

    return count_active_espp_participants(country)

###############################################################################
# Public registry expected by agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_purchase_periods_tool,
    get_period_shares_tool,
    add_tool,
    percent_change_tool,
    # -- distractors ---------------------------------------------------------
    get_random_market_price_tool,
    count_active_espp_participants_tool,
]