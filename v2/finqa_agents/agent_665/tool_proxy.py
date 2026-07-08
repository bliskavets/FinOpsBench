from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list of *smolagents*-compatible wrapper functions (TOOLS) around the
helper functions implemented in `tools_augmented.py`.  These wrappers are
identical to the ones that exist in *agent.py* but are provided here as a
stand-alone module so that external scripts (e.g. `agent_runner.py`) can import
and use them without having to load the entire agent implementation.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_metric_names,
    list_segments,
    get_segment_code_by_name,
    get_metric_id,
    get_financial_value,
    get_overall_segment_income,
    calculate_percentage_change,
    get_random_metric_value,
)

###############################################################################
# Wrapper functions – each exported as a *smolagents* tool
###############################################################################


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every metric name available in the finance database.

    Returns:
        List[str]: A list such as ``["segment income", "net sales", ...]``.
    """

    return list_metric_names()


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the human-readable names of all business segments.

    Returns:
        List[str]: e.g. ``["Overall – Company-wide", "Corrugated Packaging", ...]``.
    """

    return list_segments()


@_make_tool
def get_segment_code_by_name_tool(name_substring: str) -> Optional[str]:
    """Find a segment code by fuzzy-matching its name.

    Args:
        name_substring (str): A case-insensitive keyword expected to appear in
            the segment name (e.g. "overall").

    Returns:
        Optional[str]: The corresponding ``segment_code`` such as ``"OVR"`` if
        a match is found, otherwise ``None``.
    """

    return get_segment_code_by_name(name_substring)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal identifier (metric_id) for *metric_name*.

    Args:
        metric_name (str): Human-readable metric name (e.g. "segment income").

    Returns:
        int: Database identifier for the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_financial_value_tool(year: int, metric_name: str, segment_code: str) -> float:
    """Retrieve a numeric value from the finance DB.

    Args:
        year (int): Fiscal year (e.g. 2018).
        metric_name (str): Metric to query (e.g. "segment income").
        segment_code (str): Business segment code (e.g. "OVR").

    Returns:
        float: The requested value in the unit associated with the metric.
    """

    return get_financial_value(year, metric_name, segment_code)


@_make_tool
def get_overall_segment_income_tool(year: int) -> float:
    """Convenience helper that returns *segment income* for the company overall.

    Args:
        year (int): Fiscal year (e.g. 2017).

    Returns:
        float: Company-wide segment income for *year* (in millions USD).
    """

    return get_overall_segment_income(year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change between *old_value* and *new_value*.

    Args:
        new_value (float): The more recent value.
        old_value (float): The baseline value.
        decimals (int, optional): Number of decimal places to round to. Default
            is ``1``.

    Returns:
        float: Percentage change rounded to *decimals* places.
    """

    return calculate_percentage_change(new_value, old_value, decimals)


@_make_tool
def get_random_metric_value_tool(year: int, segment_code: str) -> float:
    """Return a random **other** metric value – purely for distraction.

    Args:
        year (int): Fiscal year of interest.
        segment_code (str): Segment code for which to retrieve the value.

    Returns:
        float: Some arbitrary metric value *not* related to segment income.
    """

    return get_random_metric_value(year, segment_code)

###############################################################################
# Public export – the exact list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_metric_names_tool,
    list_segments_tool,
    get_segment_code_by_name_tool,
    get_metric_id_tool,
    get_financial_value_tool,
    get_overall_segment_income_tool,
    calculate_percentage_change_tool,
    get_random_metric_value_tool,
]