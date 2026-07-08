from __future__ import annotations
"""tool_proxy.py
-------------------------------------------------------------------
A *thin wrapper* that exposes the helper functions in ``tools_augmented.py``
through the ``@smolagents.tools.tool`` decorator so that they can be invoked
by a ``smolagents.ToolCallingAgent``.

Each wrapper provides a **Google-style** docstring with explicit *Args* /
*Returns* sections – this is mandatory because *smolagents* auto-generates a
JSON schema from the docstring.  All parameters therefore must be documented
(or the library will raise a ``DocstringParsingException``).

The list ``TOOLS`` is imported by ``agent_runner.py`` and passed straight to
``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    list_available_metrics,
    list_contractual_categories,
    get_obligation_amount,
    compute_sum_across_categories,
    get_random_interest_rate,
    get_exchange_rate,
)

###############################################################################
# Core, task-relevant tools
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return the fiscal years for which contractual-obligation data exist.

    Returns:
        List[int]: Sorted list such as ``[2016, 2017]``.
    """

    return list_fiscal_years()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the canonical metric identifiers.

    Returns:
        List[str]: For example ``["total", "lt_1_year", "1_3_years", ...]``.
    """

    return list_available_metrics()


@_make_tool
def list_contractual_categories_tool(year: int) -> List[str]:
    """List contractual-obligation categories that have data for *year*.

    Args:
        year (int): Fiscal year of interest (e.g. ``2017``).

    Returns:
        List[str]: Category names (including the roll-up line ``"total"``).
    """

    return list_contractual_categories(year)


@_make_tool
def get_obligation_amount_tool(category: str, metric: str, year: int) -> float:
    """Return the dollar amount (in millions) for the supplied triple.

    Args:
        category (str): Obligation category (case-insensitive).
        metric (str): Metric identifier such as ``"total"``.
        year (int): Fiscal year.

    Returns:
        float: Amount expressed in *millions* of USD.
    """

    return get_obligation_amount(category, metric, year)


@_make_tool
def compute_sum_across_categories_tool(metric: str, year: int) -> float:
    """Sum amounts across *all* categories (excluding the pre-computed total).

    Args:
        metric (str): Metric identifier (e.g. ``"total"``).
        year (int): Fiscal year.

    Returns:
        float: Aggregate amount in millions of USD.
    """

    return compute_sum_across_categories(metric, year)

###############################################################################
# Distractor / auxiliary tools – not essential for the optimal solution
###############################################################################


@_make_tool
def get_random_interest_rate_tool(year: int) -> float:
    """Return a fabricated average interest rate for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Pseudo-random rate between roughly 0.5 % and 7.5 %.
    """

    return get_random_interest_rate(year)


@_make_tool
def get_exchange_rate_tool(currency_code: str) -> float:
    """Return a pseudo exchange-rate versus USD for the supplied currency.

    Args:
        currency_code (str): ISO-4217 currency code (e.g. ``"EUR"``).

    Returns:
        float: Fabricated exchange-rate value.
    """

    return get_exchange_rate(currency_code)

###############################################################################
# Public registry of all Tool objects
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_available_metrics_tool,
    list_contractual_categories_tool,
    get_obligation_amount_tool,
    compute_sum_across_categories_tool,
    get_random_interest_rate_tool,
    get_exchange_rate_tool,
]
