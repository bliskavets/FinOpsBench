from __future__ import annotations

"""tool_proxy.py
────────────────────────────────────────────────────────────────────────────
Expose the helpers found in ``tools_augmented.py`` as *smolagents* tools so
that they can be consumed by ``agent_runner.py``.  Each wrapper function is
annotated with ``@_make_tool`` *and* has a fully-specified Google-style
Docstring – this is essential because *smolagents* auto-generates the JSON
schema for every tool from the docstring.  If an argument is undocumented the
library raises a ``DocstringParsingException`` (which is what happened in the
traceback you saw).

While only a subset of these tools is strictly necessary to answer the target
question, we surface the complete public toolkit to allow richer interaction
or experimentation.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* synthetic DB helper lib
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    list_available_yoy_pairs,
    get_yoy_change,
    get_annual_value,
    get_quarterly_values,
    describe_yoy_change,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Tool wrappers (all docstrings MUST document *every* parameter)              
# ---------------------------------------------------------------------------


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every financial-metric name stored in the database.

    Args:
        None
    Returns:
        List[str]: Alphabetically-sorted metric names such as
        ``["capex", "net_income", "operating_revenue", ...]``.
    """

    return list_all_metrics()


@_make_tool
def list_available_yoy_pairs_tool(metric: str) -> List[Tuple[int, int]]:
    """Return every (year_from, year_to) pair that has YoY data for *metric*.

    Args:
        metric (str): The metric whose year-over-year pairs you want to list
            (e.g. ``"net_income"``).

    Returns:
        List[Tuple[int, int]]: Sorted list of tuples such as
        ``[(2014, 2015), (2015, 2016)]``.
    """

    return list_available_yoy_pairs(metric)


@_make_tool
def get_yoy_change_tool(metric: str, year_from: int, year_to: int) -> float:
    """Fetch the YoY change (in millions USD) for *metric* between two years.

    Args:
        metric (str): Metric name (e.g. ``"net_income"``).
        year_from (int): Earlier fiscal year.
        year_to (int): Later fiscal year.

    Returns:
        float: Positive for an increase, negative for a decrease.
    """

    return get_yoy_change(metric, year_from, year_to)


@_make_tool
def get_annual_value_tool(metric: str, year: int) -> float:
    """Return the annual value (in millions USD) for *metric*/*year*.

    Args:
        metric (str): Metric name.
        year (int): Fiscal year of interest.

    Returns:
        float: Annual total expressed in millions of USD.
    """

    return get_annual_value(metric, year)


@_make_tool
def get_quarterly_values_tool(metric: str, year: int) -> List[float]:
    """Return the four quarterly values that sum to the annual total.

    Args:
        metric (str): Metric name.
        year (int): Fiscal year.

    Returns:
        List[float]: A list of four numbers (in millions USD) for Q1–Q4.
    """

    return get_quarterly_values(metric, year)


@_make_tool
def describe_yoy_change_tool(metric: str, year_from: int, year_to: int) -> str:
    """Return a human-readable sentence describing the YoY movement.

    Args:
        metric (str): Metric name.
        year_from (int): Earlier year.
        year_to (int): Later year.

    Returns:
        str: Narrative description, e.g. "Net income increased by $3.9 million...".
    """

    return describe_yoy_change(metric, year_from, year_to)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Compute *numerator / denominator* expressed as a percentage string.

    Args:
        numerator (float): The numerator of the ratio.
        denominator (float): The denominator of the ratio.
        round_to_int (bool, optional): If ``True`` (default) the result is
            rounded to the nearest whole percent; otherwise the exact value is
            returned without rounding.

    Returns:
        str: Percentage string such as ``"356%"`` or ``"355.9%"``.
    """

    return compute_percentage(numerator, denominator, round_to_int)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*                                   
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metrics_tool,
    list_available_yoy_pairs_tool,
    get_yoy_change_tool,
    get_annual_value_tool,
    get_quarterly_values_tool,
    describe_yoy_change_tool,
    compute_percentage_tool,
]
