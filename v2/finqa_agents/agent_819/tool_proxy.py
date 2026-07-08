from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin proxy that exposes the underlying database helpers contained in
*tools_augmented.py* as *smolagents* compatible tools.  The wrappers do **not**
add any new logic – they simply forward all arguments – but they provide the
rich doc-strings that *smolagents* needs to auto-generate JSON-schemas for
function calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_years_with_interest_income,
    list_segments_for_year,
    get_interest_income_amount,
    sum_numbers,
    # Distractors – deliberately left available to the agent
    list_available_metrics_for_year_segment,
    get_segment_metric,
    get_company_metric,
)

###############################################################################
# Core tools – required for the correct solution
###############################################################################

@_make_tool
def list_all_years_with_interest_income_tool() -> List[int]:  # noqa: D401 – imperative tone is fine
    """Return every distinct fiscal year for which *interest-income* data exist.

    Returns:
        A list of years (e.g., ``[2010, 2011, 2012]``).
    """

    return list_all_years_with_interest_income()


@_make_tool
def list_segments_for_year_tool(year: int) -> List[str]:
    """Return all business segments that report *interest-income* for *year*.

    Args:
        year: Fiscal year of interest (e.g., ``2011``).

    Returns:
        A list of segment names, sorted alphabetically.
    """

    return list_segments_for_year(year)


@_make_tool
def get_interest_income_amount_tool(year: int, segment: str) -> float:
    """Return the interest-income amount (in millions) for *(year, segment)*.

    Args:
        year: Fiscal year (e.g., ``2012``).
        segment: Business segment name (e.g., ``"Consumer"``).

    Returns:
        Interest-income expressed in millions of USD.
    """

    return get_interest_income_amount(year, segment)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: A list of numeric values.

    Returns:
        Sum of the values, as ``float``.
    """

    return sum_numbers(numbers)

###############################################################################
# Supplementary / distraction tools – not required for optimal answer
###############################################################################

@_make_tool
def list_available_metrics_for_year_segment_tool(year: int, segment: str) -> List[str]:
    """List the names of other (non-interest-income) metrics available.

    Args:
        year: Fiscal year.
        segment: Business segment name.

    Returns:
        Metric names stored for the given *(year, segment)* pair.
    """

    return list_available_metrics_for_year_segment(year, segment)


@_make_tool
def get_segment_metric_tool(year: int, segment: str, metric: str) -> float:
    """Fetch an arbitrary per-segment metric (mostly a decoy).

    Args:
        year: Fiscal year.
        segment: Business segment.
        metric: Metric name (e.g., ``"fee_income"``).

    Returns:
        The metric amount, in millions of USD.
    """

    return get_segment_metric(year, segment, metric)


@_make_tool
def get_company_metric_tool(year: int, metric: str) -> float:
    """Return a company-level financial metric (irrelevant to interest-income).

    Args:
        year: Fiscal year.
        metric: Name of the company-level metric.

    Returns:
        Metric amount in millions of USD.
    """

    return get_company_metric(year, metric)

###############################################################################
# Public registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core
    list_all_years_with_interest_income_tool,
    list_segments_for_year_tool,
    get_interest_income_amount_tool,
    sum_numbers_tool,
    # Extras
    list_available_metrics_for_year_segment_tool,
    get_segment_metric_tool,
    get_company_metric_tool,
]
