from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions from ``tools_augmented.py`` to a
*smolagents* `ToolCallingAgent`.

Each helper is wrapped with ``@_make_tool`` which makes the function
callable through the JSON-based tool-calling interface that LLMs such as
OpenAI GPT models expect.

IMPORTANT:  *smolagents* parses Google/NumPy-style docstrings to build the
JSON schema for every tool.  Therefore **every argument must be explicitly
listed and described in the docstring** as well as a short “Returns”
section.  A missing description will raise a
``DocstringParsingException`` (see the traceback in the task prompt).
"""

from typing import Any, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business-logic helpers (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_product_revenue,
    fetch_service_revenue,
    fetch_total_discounts,
    fetch_income_statement_metric,
    compute_net_revenue,
    add,
    subtract,
    calculate_ratio,
    to_percentage,
)

###############################################################################
# 🛠  Wrap each helper with detailed docstrings that satisfy smolagents
###############################################################################


@_make_tool
def fetch_product_revenue_tool(year: int) -> float:
    """Return the company’s **product revenue** for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve product revenue (e.g., ``2006``).

    Returns:
        Product-revenue amount in US dollars.
    """
    return fetch_product_revenue(year)


@_make_tool
def fetch_service_revenue_tool(year: int) -> float:
    """Return the company’s **service revenue** for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve service revenue (e.g., ``2006``).

    Returns:
        Service-revenue amount in US dollars.
    """
    return fetch_service_revenue(year)


@_make_tool
def fetch_total_discounts_tool(year: int) -> float:
    """Return the total **discounts** deducted from revenue for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve discounts (e.g., ``2006``).

    Returns:
        Total discounts in US dollars (positive number).
    """
    return fetch_total_discounts(year)


@_make_tool
def fetch_income_statement_metric_tool(year: int, metric_name: str) -> float:
    """Return a specific **income-statement metric** for a fiscal year.

    Args:
        year:        Fiscal year of interest (e.g., ``2006``).
        metric_name: Name of the metric to fetch (e.g., ``"net_income"``).

    Returns:
        The requested metric value as a float (US dollars).
    """
    return fetch_income_statement_metric(year, metric_name)


@_make_tool
def compute_net_revenue_tool(product_rev: float, service_rev: float, discounts: float) -> float:
    """Combine revenue components to compute **Net Revenue**.

    Formula: ``product_rev + service_rev − discounts``.

    Args:
        product_rev: Product revenue in US dollars.
        service_rev: Service revenue in US dollars.
        discounts:   Discounts to subtract (positive number, US dollars).

    Returns:
        Net-revenue amount in US dollars.
    """
    return compute_net_revenue(product_rev, service_rev, discounts)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the arithmetic sum ``a + b``.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        Sum of ``a`` and ``b``.
    """
    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Return the arithmetic difference ``a − b``.

    Args:
        a: Minuend – the value from which *b* will be subtracted.
        b: Subtrahend – the value to subtract from *a*.

    Returns:
        Result of the subtraction as a float.
    """
    return subtract(a, b)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Return the ratio ``numerator / denominator``.

    Args:
        numerator:   Dividend (e.g., net income).
        denominator: Divisor (e.g., net revenue). Must be non-zero.

    Returns:
        Computed ratio as a float.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def to_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a decimal number as a percentage string.

    Args:
        value:    Ratio expressed as a decimal (e.g., ``0.055``).
        decimals: Number of decimal places to include in the output string.

    Returns:
        Percentage string (e.g., ``"5.5%"``).
    """
    return to_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Public list of all tool callables imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS: List[Any] = [
    fetch_product_revenue_tool,
    fetch_service_revenue_tool,
    fetch_total_discounts_tool,
    fetch_income_statement_metric_tool,
    compute_net_revenue_tool,
    add_tool,
    subtract_tool,
    calculate_ratio_tool,
    to_percentage_tool,
]
