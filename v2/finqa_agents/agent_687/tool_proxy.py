from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
so that they can be consumed by HuggingFace’s *smolagents* framework.

The agent_runner.py script expects a module-level variable called **TOOLS**
containing a list of *smolagents* ``Tool`` objects.  These objects are created
by decorating plain Python callables with ``@smolagents.tools.tool`` (imported
below as ``_make_tool``).

Each wrapper defined here is intentionally lightweight – it simply forwards the
call to the real implementation in *tools_augmented.py* while providing a
schema-rich docstring for the JSON specification that *smolagents* emits to
the language-model backend.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_metric_descriptions,
    get_metric_value,
    list_available_years,
    list_metric_codes,
    calculate_percentage_change,
)

###############################################################################
# Thin wrappers – they do nothing except add docstrings & the @tool decorator #
###############################################################################


@_make_tool
def search_metric_descriptions_tool(keyword: str) -> List[Dict[str, str]]:  # noqa: D401,E501
    """Search the metric catalogue for a *keyword*.

    Args:
        keyword: Case-insensitive substring to look for inside metric
            descriptions (e.g. "marketed").
    Returns:
        A list of dictionaries – one per matching metric – each containing:
        ``metric_code``, ``description``, and ``unit`` keys.
    """

    return search_metric_descriptions(keyword)


@_make_tool
def get_metric_value_tool(metric_code: str, year: int) -> float:  # noqa: D401,E501
    """Fetch the numeric value for *metric_code* in *year*.

    Args:
        metric_code: Unique identifier such as ``"NG_MKT"``.
        year: Calendar year (e.g. ``2011``).
    Returns:
        The numeric value stored in the warehouse.
    """

    return get_metric_value(metric_code, year)


@_make_tool
def list_available_years_tool() -> List[int]:  # noqa: D401
    """List all calendar years that have any data available."""

    return list_available_years()


@_make_tool
def list_metric_codes_tool() -> List[str]:  # noqa: D401
    """Return every ``metric_code`` that can be queried."""

    return list_metric_codes()


@_make_tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> str:  # noqa: D401,E501
    """Calculate percentage change from *original_value* to *new_value*.

    Args:
        original_value: Baseline value (denominator).
        new_value: Value to compare against the baseline.
    Returns:
        A string such as ``"+5%"`` or ``"-8%"`` rounded to the nearest whole
        percent.
    """

    return calculate_percentage_change(original_value, new_value)


###############################################################################
# Public export expected by agent_runner.py                                    #
###############################################################################

TOOLS = [
    search_metric_descriptions_tool,
    get_metric_value_tool,
    list_available_years_tool,
    list_metric_codes_tool,
    calculate_percentage_change_tool,
]
