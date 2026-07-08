from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the underlying helper functions found in *tools_augmented.py* as
smolagents-compatible tools.  Each primitive is wrapped with the
`@smolagents.tools.tool` decorator so that the LLM can invoke them via the
Tool Calling protocol.

Only a very thin shim is added – we simply forward the call to the real
implementation and provide a Google-style docstring (required by
*smolagents* for automatic JSON-schema generation).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_segments,
    get_segment_id,
    list_fiscal_years,
    list_metric_names,
    resolve_metric_code,
    get_metric_value,
    calculate_average,
    get_segment_description,  # distraction – not strictly needed
)

###############################################################################
# Wrapper helpers                                                             #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of every business segment present in the database.

    Returns:
        List[str]: Example – ``["Aeronautics", "Missiles", "Space", ...]``.
    """

    return list_business_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a human-readable *segment_name* into its numeric identifier.

    Args:
        segment_name (str): Exact segment name such as ``"Aeronautics"``.

    Returns:
        int: Internal ``segment_id`` used inside the database.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List every fiscal year for which *any* data exists.

    Returns:
        List[int]: Example – ``[2011, 2012, 2013, ...]``.
    """

    return list_fiscal_years()


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return the human-friendly names of every financial metric.

    Returns:
        List[str]: Example – ``["Net sales (millions USD)", "Operating profit (millions USD)", ...]``.
    """

    return list_metric_names()


@_make_tool
def resolve_metric_code_tool(keyword: str) -> str:
    """Resolve *keyword* to the canonical ``metric_code``.

    Args:
        keyword (str): A substring, e.g. ``"Operating profit"``.

    Returns:
        str: Code like ``"OPER_PROFIT"``.
    """

    return resolve_metric_code(keyword)


@_make_tool
def get_metric_value_tool(segment_id: int, year: int, metric_code: str) -> float:
    """Fetch a numeric value for the given *segment*, *year* and *metric*.

    Args:
        segment_id (int): Business-segment identifier.
        year (int): Fiscal year (e.g. ``2015``).
        metric_code (str): Metric code such as ``"OPER_PROFIT"``.

    Returns:
        float: The requested value.
    """

    return get_metric_value(segment_id, year, metric_code)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers* rounded to one decimal.

    Args:
        numbers (List[float]): Non-empty list of numeric inputs.

    Returns:
        float: Average rounded to 1 dp.
    """

    return calculate_average(numbers)


# ---------------------------------------------------------------------------
# Distraction / supplementary tool – not required for the optimal path
# ---------------------------------------------------------------------------


@_make_tool
def get_segment_description_tool(segment_name: str) -> str:
    """Return the descriptive text for *segment_name* (may not be useful).

    Args:
        segment_name (str): Segment name.

    Returns:
        str: Free-text description.
    """

    return get_segment_description(segment_name)


###############################################################################
# Aggregate all Tool objects into the exported list expected by agent_runner  #
###############################################################################

TOOLS = [
    list_business_segments_tool,
    get_segment_id_tool,
    list_fiscal_years_tool,
    list_metric_names_tool,
    resolve_metric_code_tool,
    get_metric_value_tool,
    calculate_average_tool,
    get_segment_description_tool,  # distraction
]

# The agent_runner.py script simply performs ``from tool_proxy import TOOLS``
# so we leave our public surface minimal.

__all__ = ["TOOLS"]