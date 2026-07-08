from __future__ import annotations
"""tool_proxy.py
=================
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
Tools.  Each callable is wrapped with the ``@tool`` decorator so that a
``ToolCallingAgent`` can invoke it.  The wrapped callables are gathered in the
``TOOLS`` list, which ``agent_runner.py`` imports when initialising the agent.

Four tools are provided:
1. list_available_metric_names_tool – discover which metrics exist.
2. get_annual_metric_value_tool      – fetch a metric’s annual value.
3. get_quarterly_metric_values_tool  – fetch quarterly values (mostly noise).
4. calculate_ratio_tool              – divide two numbers & round.
"""

from typing import List, Dict

from tools_augmented import (
    list_available_metric_names,
    get_annual_metric_value,
    get_quarterly_metric_values,
    calculate_ratio,
)

# ---------------------------------------------------------------------------
# Import the *smolagents* decorator.  If the package is unavailable (e.g. in a
# deterministic, no-LLM evaluation) we fall back to a no-op decorator so that
# importing this module never fails.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – keep import-time robustness

    def _make_tool(func):  # type: ignore
        """Fallback replacement that returns the function unchanged."""
        return func


# ---------------------------------------------------------------------------
# Wrapped tool definitions – updated docstrings fully compatible with the
# *smolagents* docstring-to-JSON-schema parser.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metric_names_tool() -> List[str]:
    """Return an alphabetically-sorted list of every financial metric.

    Returns:
        List[str]: A list containing the canonical metric names, e.g.
        ``["cash and cash equivalents", "operating cash flow", …]``.
    """

    return list_available_metric_names()


@_make_tool
def get_annual_metric_value_tool(metric_name: str, year: int) -> float:
    """Fetch the *annual* value (in millions USD) for a given metric & year.

    Args:
        metric_name (str): Canonical metric name (case-insensitive), e.g.
            ``"total debt"``.
        year (int): Four-digit fiscal year, e.g. ``2016``.

    Returns:
        float: The metric value expressed in millions of U.S. dollars.
    """

    return get_annual_metric_value(metric_name, year)


@_make_tool
def get_quarterly_metric_values_tool(metric_name: str, fiscal_year: int) -> Dict[int, float]:
    """Return quarterly values for a metric – *mostly a distraction*.

    Args:
        metric_name (str): Canonical metric name, e.g. ``"revenue"``.
        fiscal_year (int): Four-digit fiscal year for which to retrieve data.

    Returns:
        Dict[int, float]: A mapping from quarter number (``1``–``4``) to the
        recorded value (millions USD).  Example: ``{1: 123.4, 2: 150.2, …}``.
    """

    return get_quarterly_metric_values(metric_name, fiscal_year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, round_to: int | None = 2) -> float:
    """Divide *numerator* by *denominator* and round the result.

    Args:
        numerator (float): Value to be placed in the numerator.
        denominator (float): Value to be placed in the denominator.  Must not
            be zero.
        round_to (int, optional): Number of decimal places to round to.
            Defaults to ``2``.

    Returns:
        float: The rounded quotient ``numerator ÷ denominator``.
    """

    round_to = 2 if round_to is None else int(round_to)
    return calculate_ratio(numerator, denominator, round_to=round_to)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py – IMPORTANT: **order matters** only
# in terms of human readability, the agent can call by name.
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_metric_names_tool,
    get_annual_metric_value_tool,
    get_quarterly_metric_values_tool,
    calculate_ratio_tool,
]
