from __future__ import annotations

"""tool_proxy.py
=================
Expose the domain-specific helper functions found in *tools_augmented.py* as
*smolagents*-compatible Tool objects so that `agent_runner.py` can import a
single `TOOLS` list and pass it straight to the `ToolCallingAgent`.

Only thin wrappers are added – the underlying business logic lives in
`tools_augmented.py`.  Each wrapper’s docstring follows the parameter/return
conventions expected by *smolagents* so that JSON schemas can be generated
automatically.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_quarter_id,
    translate_metric_name_to_code,
    get_metric_value,
    compute_percentage,
    list_all_metrics,
    list_metrics_by_category,
)

###############################################################################
# Core tools required to solve the task
###############################################################################


@_make_tool
def lookup_quarter_id_tool(year: int, quarter: int) -> int:  # noqa: D401
    """Return the internal *quarter_id* for the given fiscal period.

    Args:
        year: Fiscal year (e.g., 2013).
        quarter: Fiscal quarter number (1-4).

    Returns:
        Surrogate integer key that uniquely identifies the requested quarter
        inside the *quarters* table.
    """

    return lookup_quarter_id(year, quarter)


@_make_tool
def translate_metric_name_to_code_tool(metric_name: str) -> str:  # noqa: D401
    """Translate a human-readable metric label to its internal *metric_code*.

    Args:
        metric_name: Case-insensitive name such as "Operating Income".

    Returns:
        The corresponding metric_code (e.g., "OP_INC").
    """

    return translate_metric_name_to_code(metric_name)


@_make_tool
def get_metric_value_tool(metric_code: str, quarter_id: int) -> float:  # noqa: D401
    """Fetch the numeric value for *metric_code* in the specified quarter.

    Args:
        metric_code: Code like "REV_SALES" or "OP_INC".
        quarter_id: Surrogate key obtained from `lookup_quarter_id_tool`.

    Returns:
        Metric value expressed in millions of USD as a float.
    """

    return get_metric_value(metric_code, quarter_id)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: D401,E501
    """Express *numerator / denominator* as a percentage string.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage formatted as a string with the requested precision, suffixed
        with "%" (e.g., "6.9%").
    """

    return compute_percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distraction tools – not required for optimal solution
###############################################################################


@_make_tool
def list_all_metrics_tool() -> List[str]:  # noqa: D401
    """Return every metric_code present in the database (alphabetical order).

    Args:
        None

    Returns:
        List of metric_code strings.
    """

    return list_all_metrics()


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """Return metric_codes that belong to a specified *category*.

    Args:
        category: Category label such as "expense" or "profitability".

    Returns:
        List of metric_code strings that match the category filter.
    """

    return list_metrics_by_category(category)

###############################################################################
# Public aggregate used by agent_runner.py
###############################################################################

TOOLS = [
    lookup_quarter_id_tool,
    translate_metric_name_to_code_tool,
    get_metric_value_tool,
    compute_percentage_tool,
    list_all_metrics_tool,
    list_metrics_by_category_tool,
]
