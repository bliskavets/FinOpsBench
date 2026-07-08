from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers found in *tools_augmented.py* as callable
*smolagents* tools so that external runners (e.g. ``agent_runner.py``) can wire
an LLM agent to them.

The wrappers below are intentionally thin: they simply forward the call to the
underlying helper after decorating the function with ``@_make_tool`` so that
*smolagents* recognises it as a tool specification.  The public constant
``TOOLS`` contains the full list of tool objects expected by
``agent_runner.py``.
"""

from typing import List

from tools_augmented import (
    get_yearly_rental_payment,
    list_year_labels_for_period,
    get_total_payment_for_period,
    get_overall_future_total,
    describe_payment_period,
    get_fx_rate,
)

# The decorator that turns a plain Python function into a smolagents Tool object
from smolagents.tools import tool as _make_tool


# ---------------------------------------------------------------------------
# Core domain-specific tool wrappers
# ---------------------------------------------------------------------------

@_make_tool
def get_yearly_rental_payment_tool(year_label: str) -> int:  # noqa: D401
    """Return the future minimum rental payment (in thousands USD) for a label.

    Args:
        year_label: A calendar year such as "2011" or the special label
            "thereafter".

    Returns:
        The committed amount (in *thousands* of USD) for the requested label.
    """
    return get_yearly_rental_payment(year_label)


@_make_tool
def list_year_labels_for_period_tool(period_name: str) -> List[str]:
    """List the year-labels composing a logical reporting period.

    Args:
        period_name: Name of the logical period (e.g. "next_24_months").

    Returns:
        List of year-labels belonging to the specified period.
    """
    return list_year_labels_for_period(period_name)


@_make_tool
def get_total_payment_for_period_tool(period_name: str) -> int:
    """Return the pre-computed aggregate payment for a period, if available.

    Args:
        period_name: Logical period name such as "next_24_months" or
            "future_total".

    Returns:
        Total amount (in thousands USD) for the period.
    """
    return get_total_payment_for_period(period_name)


@_make_tool
def get_overall_future_total_tool() -> int:
    """Return the grand total of *all* future minimum rental payments.

    Returns:
        Aggregate amount (in thousands USD) representing all future payments.
    """
    return get_overall_future_total()

# ---------------------------------------------------------------------------
# Supplementary / distractor tools
# ---------------------------------------------------------------------------

@_make_tool
def describe_payment_period_tool(period_name: str) -> str:
    """Return the human-readable description of a payment period.

    Args:
        period_name: Name of the logical period (e.g. "next_24_months").

    Returns:
        Free-text description stored in the database.
    """
    return describe_payment_period(period_name)


@_make_tool
def get_fx_rate_tool(currency_code: str) -> float:
    """Return the latest FX rate for a given ISO currency code.

    Args:
        currency_code: Three-letter ISO currency code (e.g. "EUR").

    Returns:
        Most recent USD/FC spot rate stored in the database.
    """
    return get_fx_rate(currency_code)


# ---------------------------------------------------------------------------
# Public: list of tool objects expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_yearly_rental_payment_tool,
    list_year_labels_for_period_tool,
    get_total_payment_for_period_tool,
    get_overall_future_total_tool,
    describe_payment_period_tool,  # distractor
    get_fx_rate_tool,              # distractor
]
