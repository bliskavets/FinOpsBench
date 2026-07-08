from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in ``tools_augmented`` as
*smolagents*-compatible tools so that ``agent_runner.py`` can import and use
them.  Each wrapper is decorated with ``@_make_tool`` which converts the plain
Python callable into a *Tool* object understood by *smolagents*.

Important: *smolagents* validates a tool’s signature by parsing its docstring,
and **every parameter must be documented**.  The previous version failed that
requirement, so the wrappers below include explicit *Args* / *Returns*
sections for friction-free JSON-schema generation.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic imports – nothing fancy, just forward the calls
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_metrics,
    get_metric_value,
    get_treasury_shares,
    calculate_percentage_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[Tuple[str, str]]:  # noqa: D401
    """Return the full list of companies stored in the database.

    Returns:
        List[Tuple[str, str]]: A list where each element is ``(ticker, company_name)``.
    """

    return list_companies()


@_make_tool
def list_metrics_tool() -> List[Tuple[str, str]]:  # noqa: D401
    """List every financial metric tracked in the database.

    Returns:
        List[Tuple[str, str]]: Each tuple contains ``(metric_code, description)``.
    """

    return list_metrics()


@_make_tool
def get_metric_value_tool(ticker: str, metric_code: str, year: int) -> float:  # noqa: D401
    """Fetch the numerical value of a metric for a specific company and year.

    Args:
        ticker (str): Stock-market ticker symbol, e.g. ``"LMCO"``.
        metric_code (str): Internal metric identifier, e.g. ``"basic_shares"``.
        year (int): Fiscal year of interest, e.g. ``2016``.

    Returns:
        float: The requested metric value.
    """

    return get_metric_value(ticker, metric_code, year)


@_make_tool
def get_treasury_shares_tool(ticker: str, year: int) -> float:  # noqa: D401
    """Return the number of treasury shares held (distractor metric).

    Args:
        ticker (str): Company ticker symbol.
        year (int): Fiscal year.

    Returns:
        float: Treasury shares held (in millions).
    """

    return get_treasury_shares(ticker, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent data point.
        old_value (float): The historical data point to compare against.

    Returns:
        float: Percentage change expressed as a signed float (e.g., ``-3.5``).
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a numeric percentage as a human-readable string.

    Args:
        value (float): Numeric percentage to format.
        decimals (int, optional): Number of decimal places to display. Default is ``1``.

    Returns:
        str: Formatted percentage string, e.g., ``"-3.5%"``.
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Export the list of tools that *agent_runner.py* expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_metrics_tool,
    get_metric_value_tool,
    get_treasury_shares_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
]
