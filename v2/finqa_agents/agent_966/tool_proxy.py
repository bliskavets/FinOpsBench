from __future__ import annotations

"""tool_proxy.py – Provides @_make_tool-wrapped callables for *smolagents*.

This thin adapter exposes exactly the same public helpers that live in
`tools_augmented.py`, but in a format that HuggingFace's *smolagents* can
consume.  The agent_runner.py script simply does:

    from tool_proxy import TOOLS

and passes that list to the ToolCallingAgent.  Hence we must:
  1) Import the raw Python callables defined in *tools_augmented.py*.
  2) Wrap each one with the `@_make_tool` decorator from *smolagents.tools* so
     they carry the metadata the library expects (argument schema, etc.).
  3) Collect the wrapped versions into a list called `TOOLS`.

No extra functionality is added – the wrapper functions are trivial one-liners
that delegate to the underlying implementation.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
#  Import the *real* implementations from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metrics_for_segment,
    get_metric_value,
    add_numbers,
    calculate_percentage,
    get_random_financial_fact,
)

# ---------------------------------------------------------------------------
#  One-to-one wrappers with rich docstrings (required by smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return the names of every business segment in the synthetic database.

    Returns:
        List[str]: A list such as ["Consolidated", "Asia", ...].
    """

    return list_available_segments()


@_make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List all metric identifiers recorded for *segment_name*.

    Args:
        segment_name (str): Human-readable label like "Consolidated".

    Returns:
        List[str]: e.g. ["net_income", "income_tax_expense", ...].
    """

    return list_metrics_for_segment(segment_name)


@_make_tool
def get_metric_value_tool(segment_name: str, year: int, metric_name: str) -> float:
    """Fetch a single numeric value (in millions) from the database.

    Args:
        segment_name (str): Segment to query, e.g. "Consolidated".
        year (int): Fiscal year (e.g. 2013).
        metric_name (str): Metric identifier, e.g. "net_income".

    Returns:
        float: The requested amount expressed in *millions* of USD.
    """

    return get_metric_value(segment_name, year, metric_name)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a (float): First operand.
        b (float): Second operand.

    Returns:
        float: a + b
    """

    return add_numbers(a, b)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute (numerator / denominator) × 100.

    Args:
        numerator (float): The numerator of the ratio.
        denominator (float): The denominator; must not be zero.

    Returns:
        float: Percentage value.
    """

    return calculate_percentage(numerator, denominator)


@_make_tool
def get_random_financial_fact_tool(segment_name: str, year: int) -> str:
    """Return a whimsical financial fact (primarily a distractor tool).

    Args:
        segment_name (str): Segment to sample from.
        year (int): Fiscal year.

    Returns:
        str: A random trivia string about that segment/year.
    """

    return get_random_financial_fact(segment_name, year)


# ---------------------------------------------------------------------------
#  Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_segments_tool,
    list_metrics_for_segment_tool,
    get_metric_value_tool,
    add_numbers_tool,
    calculate_percentage_tool,
    get_random_financial_fact_tool,
]
