from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *smolagents*-compatible tool layer that simply wraps the pure-Python
functions implemented in ``tools_augmented.py``.

Only the symbol ``TOOLS`` is imported by *agent_runner.py*; it must be a list
containing the callable tool objects (i.e. the wrapper functions decorated
with ``@smolagents.tools.tool``).

NOTE – JSON-schema restrictions
-------------------------------
The *smolagents* package converts a tool’s signature into an OpenAI JSON
schema.  Complex typing annotations such as ``List[Tuple[float, float]]`` are
not currently supported because OpenAI expects the ``items`` schema to be
fully specified.  A previous revision attempted to expose such a signature
and the OpenAI backend rejected it with a 400-error:
    "Invalid schema … array schema missing items."

To avoid this, the wrapper for *compute_min_low_max_high* now receives two
parallel ``List[float]`` arguments – one for the low-rate values and one for
the high-rate values.  This produces a JSON schema that OpenAI accepts while
retaining exactly the same expressive power.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_active_plans_by_scope,
    get_expected_return_range_for_plan,
    compute_min_low_max_high,
    compute_average_rate,
    # Noise / distraction helpers
    get_currency_rate,
    get_plan_country,
)

###############################################################################
# Core tools – required to solve the task
###############################################################################


@_make_tool
def list_active_plans_by_scope_tool(scope_name: str) -> List[Tuple[int, str]]:
    """Return all *active* pension plans that belong to the supplied scope.

    Args:
        scope_name: The scope label, for example ``"International"`` or
            ``"US Qualified"``.

    Returns:
        A list of ``(plan_id, plan_name)`` pairs sorted alphabetically by
        *plan_name*.
    """

    return list_active_plans_by_scope(scope_name)


@_make_tool
def get_expected_return_range_for_plan_tool(plan_id: int, fiscal_year: int) -> Tuple[float, float]:
    """Retrieve the expected return range for a single plan and fiscal year.

    Args:
        plan_id: Internal identifier of the pension plan.
        fiscal_year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A tuple ``(low_rate, high_rate)`` where both numbers are expressed as
        raw percentage values (e.g. ``2.25`` represents **2.25%**).
    """

    return get_expected_return_range_for_plan(plan_id, fiscal_year)


@_make_tool
def compute_min_low_max_high_tool(low_rates: List[float], high_rates: List[float]) -> Tuple[float, float]:
    """Collapse several ranges into a single pair ``(min_low, max_high)``.

    Args:
        low_rates: A list containing the lower-bound rate from each range.
        high_rates: A list containing the upper-bound rate from each range.
            **Must** be the same length as *low_rates*.

    Returns:
        Tuple[float, float]:
            * ``min_low``  – the smallest value among *low_rates*.
            * ``max_high`` – the largest value among *high_rates*.
    """

    if len(low_rates) != len(high_rates):
        raise ValueError("low_rates and high_rates must be the same length.")
    paired_ranges = list(zip(low_rates, high_rates))
    return compute_min_low_max_high(paired_ranges)


@_make_tool
def compute_average_rate_tool(low_rate: float, high_rate: float) -> str:
    """Compute the arithmetic mean of two rates and format it with a percent.

    Args:
        low_rate: The lower-bound rate (e.g. ``2.25`` for **2.25%**).
        high_rate: The upper-bound rate (e.g. ``7.00`` for **7.00%**).

    Returns:
        The average of the two inputs, rounded to two decimal places and
        suffixed with ``"%"`` – for example ``"4.62%"``.
    """

    return compute_average_rate(low_rate, high_rate)

###############################################################################
# Supplementary / distraction tools – *not* required for the optimal answer
###############################################################################


@_make_tool
def get_currency_rate_tool(currency: str, year: int) -> float:
    """Return the FX conversion rate of *currency* → USD for the given year.

    Args:
        currency: ISO-4217 currency code (e.g. ``"EUR"``).
        year: Calendar year of interest (e.g. ``2013``).

    Returns:
        The average conversion rate of the specified currency against USD for
        the requested year.
    """

    return get_currency_rate(currency, year)


@_make_tool
def get_plan_country_tool(plan_id: int) -> str:
    """Return the ISO-3166 country code associated with a pension plan.

    Args:
        plan_id: Internal identifier of the pension plan.

    Returns:
        Two-letter ISO country code (for example ``"DE"`` or ``"JP"``).
    """

    return get_plan_country(plan_id)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_active_plans_by_scope_tool,
    get_expected_return_range_for_plan_tool,
    compute_min_low_max_high_tool,
    compute_average_rate_tool,
    # Noise / distraction tools
    get_currency_rate_tool,
    get_plan_country_tool,
]
