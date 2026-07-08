from __future__ import annotations

"""tool_proxy.py

A light-weight bridge that exposes the domain-specific helpers defined in
``tools_augmented.py`` as smolagents-compatible *tools* so that
``agent_runner.py`` can build and run an agent without importing the entire
agent implementation.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics,
    get_metric_id,
    get_reserve_amount,
    calculate_ratio,
    format_as_percentage,
    get_cedent_risk_rating,
    get_average_open_claims,
)

# smolagents' decorator that converts a plain function into a Tool instance
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers – each wrapper contains a full docstring so that smolagents
# can auto-generate JSON schemas for function arguments.
###############################################################################

@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Return reserve metric names containing *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for (case insensitive).

    Returns:
        A list of matching metric names.
    """
    return search_metrics(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric_name* into its internal numeric identifier.

    Args:
        metric_name: Exact name of the metric as stored in the database.

    Returns:
        Integer primary-key of the metric in the *metrics* table.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_reserve_amount_tool(metric_id: int, year: int) -> float:
    """Fetch the monetary reserve *amount* for a given metric and year.

    Args:
        metric_id: Numeric metric identifier obtained via ``get_metric_id``.
        year: Fiscal year (e.g., 2011).

    Returns:
        Amount (USD millions) for the specified metric/year combination.
    """
    return get_reserve_amount(metric_id, year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 6) -> float:
    """Compute *numerator / denominator*, rounded to *decimals* places.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimals: Number of decimal places to round to (default: 6).

    Returns:
        The rounded ratio.
    """
    return calculate_ratio(numerator, denominator, decimals)


@_make_tool
def format_as_percentage_tool(ratio: float, decimals: int = 1) -> str:
    """Convert a numeric *ratio* (e.g., 0.439) to a percentage string.

    Args:
        ratio: Ratio expressed as a float.
        decimals: Number of decimal places to include (default: 1).

    Returns:
        Human-readable percentage string, e.g., "43.9%".
    """
    return format_as_percentage(ratio, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – *not required* for the optimal plan but
# included for completeness so the agent can choose to call them.
# ---------------------------------------------------------------------------

@_make_tool
def get_cedent_risk_rating_tool(cedent_name: str) -> Optional[str]:
    """Retrieve the latest recorded risk rating for *cedent_name*.

    Args:
        cedent_name: Name of the cedent (re/insured counter-party).

    Returns:
        Risk-rating string (e.g., "A", "BBB") or *None* if unavailable.
    """
    return get_cedent_risk_rating(cedent_name)


@_make_tool
def get_average_open_claims_tool(metric_name: str, start_year: int, end_year: int) -> float:
    """Return the average *open* claim count for *metric_name* over a period.

    Args:
        metric_name: Reserve metric name.
        start_year: First year in the averaging window (inclusive).
        end_year: Last year in the averaging window (inclusive).

    Returns:
        Average number of open claims between *start_year* and *end_year*.
    """
    return get_average_open_claims(metric_name, start_year, end_year)


###############################################################################
# Public export – the list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    search_metrics_tool,
    get_metric_id_tool,
    get_reserve_amount_tool,
    calculate_ratio_tool,
    format_as_percentage_tool,
    get_cedent_risk_rating_tool,
    get_average_open_claims_tool,
]
