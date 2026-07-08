from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as
HuggingFace **smolagents** tools so that *agent_runner.py* can import a
ready-to-use `TOOLS` list.

The *smolagents.tools.tool* decorator performs runtime validation of the
wrapped function's signature **and** its docstring.  Each parameter must
be documented in an *Args* section; a *Returns* section is also
recommended.  Missing descriptions will raise a
`DocstringParsingException`, which is what happened in the previous
revision.  This version supplies fully-compliant docstrings for every
wrapped function.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions (imported from our toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics,
    get_metric_description,
    list_years_for_metric,
    get_metric_value,
    calculate_percentage_change,
    format_as_percentage,
    get_consolidated_revenue,  # « decoy
)

###############################################################################
# Wrap each helper with @_make_tool so the agent can invoke them.
###############################################################################


@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Return metric codes whose description contains *keyword*.

    Args:
        keyword: Sub-string to search for inside metric descriptions.  The
            match is case-insensitive and can occur anywhere in the
            description.

    Returns:
        A list of matching metric codes sorted alphabetically.  The list is
        empty if no descriptions contain *keyword*.
    """

    return search_metrics(keyword)


@_make_tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description for *metric_code*.

    Args:
        metric_code: A short identifier such as ``"EQ_REV"``.

    Returns:
        The description string stored in the *metrics* table for the supplied
        code.
    """

    return get_metric_description(metric_code)


@_make_tool
def list_years_for_metric_tool(metric_code: str) -> List[int]:
    """List years that contain data for *metric_code*.

    Args:
        metric_code: Metric identifier (e.g., ``"EQ_REV"``).

    Returns:
        A sorted list of integer years, for example ``[2000, 2001, 2002]``.
    """

    return list_years_for_metric(metric_code)


@_make_tool
def get_metric_value_tool(metric_code: str, year: int) -> float:
    """Retrieve the value (USD millions) for a metric in a given year.

    Args:
        metric_code: Metric identifier (e.g., ``"EQ_REV"``).
        year: Calendar year (e.g., ``2001``).

    Returns:
        The numeric value stored in the database expressed in millions of
        U.S. dollars.
    """

    return get_metric_value(metric_code, year)


@_make_tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> int:
    """Compute the percentage change from *original_value* to *new_value*.

    Args:
        original_value: Baseline figure.
        new_value:      New figure that is being compared to the baseline.

    Returns:
        The percentage change rounded to the nearest whole number.  Negative
        values denote a decline.
    """

    return calculate_percentage_change(original_value, new_value)


@_make_tool
def format_as_percentage_tool(value: float) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value: Numeric value such as ``-54``.

    Returns:
        A string representation like ``"-54%"``.
    """

    return format_as_percentage(value)


###############################################################################
# Distractor tool (not required for the optimal solution but exposed anyway)
###############################################################################


@_make_tool
def get_consolidated_revenue_tool(year: int) -> float:
    """Return consolidated company revenue for *year* (decoy).

    Args:
        year: Calendar year for which consolidated revenue is requested.

    Returns:
        Consolidated revenues (USD millions) that include fully-owned
        subsidiaries.  This data is **not** needed to answer the primary
        question but is provided to increase the tool set size.
    """

    return get_consolidated_revenue(year)


# ---------------------------------------------------------------------------
# Public TOOLS list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    search_metrics_tool,
    get_metric_description_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    get_consolidated_revenue_tool,  # decoy
]
