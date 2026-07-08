from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same helper-functions that live in *tools_augmented.py* as
smolagents-compatible Tool objects so that *agent_runner.py* can import the
``TOOLS`` list and pass it straight into a ``ToolCallingAgent``.
"""

from typing import List

from tools_augmented import (
    list_segments,
    list_metric_categories,
    list_metrics_in_category,
    find_metric_code,
    get_metric_value,
    percentage_point_change,
)

# ---------------------------------------------------------------------------
# Try to import the smolagents decorator.  If – for whatever reason – the
# package is not present (e.g. during static analysis or unit tests that do not
# exercise the LLM path), fall back to a no-op decorator so that *import* still
# succeeds.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    def _make_tool(func):  # type: ignore
        """Fallback that simply returns the original function unchanged."""
        return func


###############################################################################
# Core tools – these are the *only* functions required to solve the task.
###############################################################################

@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names stored in the synthetic database.

    Returns:
        List[str]: e.g. ``["Consolidated", "Utility", "International", ...]``.
    """
    return list_segments()


@_make_tool
def list_metric_categories_tool() -> List[str]:
    """Return the high-level metric category names (Liquidity, Leverage, …).

    Returns:
        List[str]: Category names present in the database.
    """
    return list_metric_categories()


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List human-readable metric names that belong to *category_name*.

    Args:
        category_name (str): Category to inspect (case-insensitive),
            e.g. ``"Liquidity"``.

    Returns:
        List[str]: Metric names under the chosen category.
    """
    return list_metrics_in_category(category_name)


@_make_tool
def find_metric_code_tool(metric_name_snippet: str) -> str:
    """Return the machine-readable code that matches *metric_name_snippet*.

    Args:
        metric_name_snippet (str): Sub-string to search for within the
            human-readable metric names, e.g. ``"cash-to-debt"``.

    Returns:
        str: Corresponding ``metric_code`` such as ``"cash_to_debt_ratio"``.
    """
    return find_metric_code(metric_name_snippet)


@_make_tool
def get_metric_value_tool(
    metric_code: str,
    year: int,
    segment_name: str = "Consolidated",
) -> float:
    """Retrieve the percentage value for *metric_code* / *year* / *segment*.

    Args:
        metric_code (str): Machine-readable metric identifier.
        year (int): Fiscal year, e.g. ``2006``.
        segment_name (str, optional): Business segment label. Defaults to
            ``"Consolidated"``.

    Returns:
        float: Metric value expressed as a percentage (e.g. ``2.9``).
    """
    return get_metric_value(metric_code, year, segment_name)


@_make_tool
def percentage_point_change_tool(new_value: float, old_value: float) -> float:
    """Compute the difference (new – old) rounded to one decimal place.

    Args:
        new_value (float): The newer percentage figure.
        old_value (float): The earlier percentage figure.

    Returns:
        float: Change in percentage points, rounded to one decimal place.
    """
    return percentage_point_change(new_value, old_value)


# ---------------------------------------------------------------------------
# The list that *agent_runner.py* expects to find.
# ---------------------------------------------------------------------------
TOOLS = [
    list_segments_tool,
    list_metric_categories_tool,
    list_metrics_in_category_tool,
    find_metric_code_tool,
    get_metric_value_tool,
    percentage_point_change_tool,
]
