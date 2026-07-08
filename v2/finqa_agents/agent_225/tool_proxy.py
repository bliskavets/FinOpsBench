from __future__ import annotations

"""tool_proxy.py

This file exposes the domain-specific helper functions located in
`tools_augmented.py` as *smolagents*-compatible tools so that the user can run
`agent_runner.py` with **their own** reasoning logic.

Every public function below is a very thin wrapper around the real implementation
and is decorated with `@tool` (imported as `_make_tool`).  The wrappers exist
only so that *smolagents* can automatically derive a JSON schema from each
function’s signature & docstring.
"""

from typing import List

from tools_augmented import (
    add_two_numbers,
    calculate_percentage_truncate,
    get_interest_gross,
    get_metric_value,
    get_net_utb_effective_tax_rate,
    get_penalties_gross,
    list_available_metric_names,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# 1.  Simple re-exports – every function is wrapped so that smolagents “sees”
#     a clean docstring and therefore generates the proper JSON schema.
###############################################################################


@_make_tool
def list_available_metric_names_tool() -> List[str]:
    """Return a list of all metric names stored in the finance database.

    Args:
        None
    Returns:
        A list of metric names present in the SQLite database.
    """

    return list_available_metric_names()


@_make_tool
def get_metric_value_tool(metric_name: str, iso_date: str) -> float:
    """Fetch a numeric metric directly from the database.

    Args:
        metric_name: Exact name of the metric as stored in the DB, e.g.
            "net_utb_effective_tax_rate".
        iso_date: Date in ISO format (YYYY-MM-DD) for which the value is
            requested.
    Returns:
        The metric value in *millions of USD*.
    """

    return get_metric_value(metric_name, iso_date)


@_make_tool
def get_interest_gross_tool(iso_date: str) -> float:
    """Return the **interest** component (millions USD) of accrued interest &
    penalties on a particular date.

    Args:
        iso_date: Date (YYYY-MM-DD) for which to retrieve the amount.
    Returns:
        Interest component in millions USD.
    """

    return get_interest_gross(iso_date)


@_make_tool
def get_penalties_gross_tool(iso_date: str) -> float:
    """Return the **penalties** component (millions USD) of accrued interest &
    penalties on a particular date.

    Args:
        iso_date: Date (YYYY-MM-DD).
    Returns:
        Penalties component in millions USD.
    """

    return get_penalties_gross(iso_date)


@_make_tool
def get_net_utb_effective_tax_rate_tool(iso_date: str) -> float:
    """Return the *net* UTB amount that affects the effective tax rate.

    Args:
        iso_date: Date (YYYY-MM-DD).
    Returns:
        Net UTB in millions USD.
    """

    return get_net_utb_effective_tax_rate(iso_date)


@_make_tool
def add_two_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum *a + b*.

    Args:
        a: First addend.
        b: Second addend.
    Returns:
        The sum `a + b`.
    """

    return add_two_numbers(a, b)


@_make_tool
def calculate_percentage_truncate_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute `(numerator / denominator) × 100`, truncate, and format.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator (must be non-zero).
        decimals: Number of decimal places to keep *after truncation*.
    Returns:
        A percentage string such as "19.4%".
    """

    return calculate_percentage_truncate(numerator, denominator, decimals)

###############################################################################
# 2.  Aggregate the tool functions into the list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_available_metric_names_tool,
    get_metric_value_tool,
    get_interest_gross_tool,
    get_penalties_gross_tool,
    get_net_utb_effective_tax_rate_tool,
    add_two_numbers_tool,
    calculate_percentage_truncate_tool,
]
