from __future__ import annotations

"""tool_proxy.py
=================
Expose helper functions from ``tools_augmented.py`` as *smol-agents* tools so
that ``agent_runner.py`` can build a ``ToolCallingAgent``.  The list exported
as ``TOOLS`` must therefore contain *callable* objects that have been decorated
with ``@smolagents.tools.tool``.

The only run-time requirement enforced by *smol-agents* is that every argument
listed in a tool’s signature also appears in the function’s docstring under an
"Args:" / "Parameters:" section.  The previous version of this file omitted a
parameter description for the ``year`` argument of
``get_expense_breakdown_tool`` which caused a
``DocstringParsingException``.  This revision adds the missing docstring entry
so that JSON-schema generation succeeds.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_metrics,
    get_year_over_year_changes,
    get_percent_change,
    list_expense_categories,  # decoy
    get_expense_breakdown,    # decoy
)

###############################################################################
# Primary, solution-relevant tools
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every financial metric tracked in the synthetic database.

    Args:
    Returns:
        A list of metric names (e.g. ``["depreciation", "revenue", …]``).
    """
    return list_available_metrics()


@_make_tool
def get_year_over_year_changes_tool(metric_name: str) -> List[Dict]:
    """Return all year-over-year change records for the specified *metric_name*.

    Args:
        metric_name: Financial metric (e.g. "depreciation").

    Returns:
        List of dicts with keys ``year``, ``compare_to_year``, ``percent_change``.
    """
    return get_year_over_year_changes(metric_name)


@_make_tool
def get_percent_change_tool(metric_name: str, year: int, compare_to_year: int) -> int:
    """Return the YoY percent change for *metric_name* in *year* vs *compare_to_year*.

    Args:
        metric_name: Name of the metric (e.g. "depreciation").
        year: The *current* fiscal year (e.g. 2014).
        compare_to_year: The base / prior year (e.g. 2013).

    Returns:
        Signed integer percentage (e.g. 7 → +7 %, -2 → –2 %).
    """
    return get_percent_change(metric_name, year, compare_to_year)

###############################################################################
# Decoy / distraction tools (not required for the optimal solution path)
###############################################################################

@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return the set of expense categories stored in the database (decoy).

    Args:
    Returns:
        A list of category names (e.g. ``["fuel", "taxes", …]``).
    """
    return list_expense_categories()


@_make_tool
def get_expense_breakdown_tool(year: int) -> Dict[str, float]:
    """Return a mapping {category → amount_musd} for the given *year* (decoy).

    Args:
        year: Fiscal year for which the expense breakdown is requested
              (e.g. 2014).

    Returns:
        Dictionary whose keys are expense categories and whose values are
        amounts expressed in *millions of USD*.
    """
    return get_expense_breakdown(year)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    get_year_over_year_changes_tool,
    get_percent_change_tool,
    list_expense_categories_tool,  # decoy
    get_expense_breakdown_tool,    # decoy
]
