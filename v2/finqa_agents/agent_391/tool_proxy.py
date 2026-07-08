from __future__ import annotations

"""tool_proxy.py – expose helpers from tools_augmented.py as *smolagents* tools.

The evaluation harness (agent_runner.py) imports a module-level variable called
`TOOLS` – a list of *smolagents* `Tool` objects.  Each wrapper below simply
forwards to the real implementation in **tools_augmented.py** while providing a
fully-specified Google-style docstring so that *smolagents* can auto-generate a
JSON schema for the tool.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_discontinued_segments,
    get_available_years_for_segment,
    list_metric_codes,
    get_metric_nice_name,
    get_metric_value,
    get_net_sales,
    get_income_from_operations,
)

###############################################################################
# Core wrappers – EACH docstring contains an Args/Returns section required by
# smolagents for JSON-schema extraction.
###############################################################################


@_make_tool
def list_discontinued_segments_tool() -> List[str]:
    """Return business segments whose status is **discontinued**.

    Returns:
        List[str]: Alphabetically-sorted list of segment names, e.g.
        ``["Glass (Discontinued)", "Legacy Plastics (Discontinued)"]``.
    """

    return list_discontinued_segments()


@_make_tool
def get_available_years_for_segment_tool(segment_name: str) -> List[int]:
    """List fiscal years for which *any* metric exists for a segment.

    Args:
        segment_name (str): Exact segment name coming from
            ``list_discontinued_segments_tool``.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2014, 2015, 2016]``).
    """

    return get_available_years_for_segment(segment_name)


@_make_tool
def list_metric_codes_tool() -> List[str]:
    """Return **all** metric codes stored in the database.

    Returns:
        List[str]: For example ``["NET_SALES", "INCOME_FROM_OPERATIONS", ...]``.
    """

    return list_metric_codes()


@_make_tool
def get_metric_nice_name_tool(metric_code: str) -> Optional[str]:
    """Translate an internal metric code to a human-readable label.

    Args:
        metric_code (str): Metric code such as ``"INCOME_FROM_OPERATIONS"``.

    Returns:
        Optional[str]: The pretty label (e.g. ``"Income From Operations"``) or
        ``None`` if the code is unknown.
    """

    return get_metric_nice_name(metric_code)


@_make_tool
def get_metric_value_tool(segment_name: str, metric_code: str, year: int) -> Optional[float]:
    """Fetch the numeric value for *(segment, metric, year)*.

    Args:
        segment_name (str): Business-segment name.
        metric_code  (str): Metric code (e.g. ``"NET_SALES"``).
        year         (int): Fiscal year, e.g. ``2016``.

    Returns:
        Optional[float]: The stored value (usually in millions of USD) or
        ``None`` when the triplet is missing.
    """

    return get_metric_value(segment_name, metric_code, year)


@_make_tool
def get_net_sales_tool(segment_name: str, year: int) -> Optional[float]:
    """Convenience wrapper returning **Net Sales** for a segment/year.

    Args:
        segment_name (str): Business-segment name.
        year         (int): Fiscal year.

    Returns:
        Optional[float]: Net-sales figure (millions USD) or ``None``.
    """

    return get_net_sales(segment_name, year)


@_make_tool
def get_income_from_operations_tool(segment_name: str, year: int) -> Optional[float]:
    """Convenience wrapper returning **Income From Operations**.

    Args:
        segment_name (str): Business-segment name.
        year         (int): Fiscal year.

    Returns:
        Optional[float]: Income-from-operations figure (millions USD) or
        ``None``.
    """

    return get_income_from_operations(segment_name, year)


###############################################################################
# Public export – the list of tool objects expected by agent_runner.py
###############################################################################

TOOLS = [
    list_discontinued_segments_tool,
    get_available_years_for_segment_tool,
    list_metric_codes_tool,
    get_metric_nice_name_tool,
    get_metric_value_tool,
    get_net_sales_tool,
    get_income_from_operations_tool,
]
