from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This module exposes a *smolagents*-compatible list of tool wrappers that
proxy every public helper defined in `tools_augmented.py`.

The `agent_runner.py` script imports the symbol `TOOLS` from this file and
feeds it directly to `smolagents.ToolCallingAgent`.  Therefore we must:
    1.  Import the raw business-logic helpers from `tools_augmented`.
    2.  Wrap each helper with the `@smolagents.tools.tool` decorator so the
        agent can invoke them via the function-calling protocol.
    3.  Export a list named `TOOLS` that contains **each** wrapped function in
        the order we consider convenient (order is not important to the
        framework but keeps things tidy).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories as _list_categories,
    list_metrics_in_category as _list_metrics_in_category,
    describe_metric as _describe_metric,
    get_metric_value as _get_metric_value,
    get_weighted_avg_risk_free_rate as _get_weighted_avg_risk_free_rate,
    get_dividend_yield as _get_dividend_yield,
    compare_two_metrics as _compare_two_metrics,
)

###############################################################################
# Wrapped tools – exposed to the LLM agent
###############################################################################


@_make_tool
def list_categories() -> List[str]:
    """Return every category name stored in the analytical database."""

    return _list_categories()


@_make_tool
def list_metrics_in_category(category_name: str) -> List[str]:
    """List all metric codes that belong to a given category.

    Args:
        category_name: Exact name of the category whose metric codes you want
            to list.

    Returns:
        Ordered list of metric codes residing in the category.
    """

    return _list_metrics_in_category(category_name)


@_make_tool
def describe_metric(metric_code: str) -> Optional[str]:
    """Retrieve a human-readable label/description for a metric code.

    Args:
        metric_code: Canonical metric identifier, e.g. ``"dividend_yield"``.

    Returns:
        The metric label if it exists, otherwise ``None``.
    """

    return _describe_metric(metric_code)


@_make_tool
def get_metric_value(metric_code: str, fiscal_year: int) -> Optional[float]:
    """Generic accessor returning the numeric percentage for (*metric*, *year*).

    Args:
        metric_code: Canonical metric identifier (e.g. ``"weighted_avg_risk_free_rate"``).
        fiscal_year: Fiscal year the value relates to (e.g. ``2013``).

    Returns:
        The numeric percentage value, or ``None`` if no data are available.
    """

    return _get_metric_value(metric_code, fiscal_year)


@_make_tool
def get_weighted_avg_risk_free_rate(year: int) -> Optional[float]:
    """Convenience wrapper for the weighted-average risk-free rate.

    Args:
        year: Fiscal year (e.g. 2013).

    Returns:
        Risk-free rate in percentage points, or ``None`` if unavailable.
    """

    return _get_weighted_avg_risk_free_rate(year)


@_make_tool
def get_dividend_yield(year: int) -> Optional[float]:
    """Return the dividend yield for a specified fiscal year.

    Args:
        year: Fiscal year (e.g. 2013).

    Returns:
        Dividend yield percentage, or ``None`` if unavailable.
    """

    return _get_dividend_yield(year)


@_make_tool
def compare_two_metrics(metric_code_a: str, metric_code_b: str, year: int) -> Optional[str]:
    """Compare two metrics for the same fiscal year.

    Args:
        metric_code_a: Canonical code of the *first* metric.
        metric_code_b: Canonical code of the *second* metric.
        year: Fiscal year to perform the comparison for.

    Returns:
        "A>B" if the first metric exceeds the second; "A<B" if it is lower;
        "A=B" if they are equal; or ``None`` if any data are missing.
    """

    return _compare_two_metrics(metric_code_a, metric_code_b, year)


# ---------------------------------------------------------------------------
# Public list of tools expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_categories,
    list_metrics_in_category,
    describe_metric,
    get_metric_value,
    get_weighted_avg_risk_free_rate,
    get_dividend_yield,
    compare_two_metrics,
]
