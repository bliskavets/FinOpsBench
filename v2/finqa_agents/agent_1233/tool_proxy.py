"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-database helpers as **smolagents**-compatible
TOOLS so that `agent_runner.py` can import and use them.

Every public tool:
• Is wrapped with `@_make_tool` from *smolagents*.
• Provides a Google-style docstring (required by *smolagents* parser).
• Only calls the underlying helper from `tools_augmented.py` – no extra logic
  except where we need to coerce `None → 0.0` to remain JSON-serialisable.
"""
from __future__ import annotations

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_categories,
    list_metric_names_in_category,
    list_years_for_metric,
    get_metric_value_for_year,
    describe_metric,
    get_currency_for_metric,
    get_random_footnote,
)

###############################################################################
# Core analytical tools – likely required to solve the task
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every *metric category* present in the database.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """
    return list_categories()


@_make_tool
def list_metric_names_in_category_tool(category_name: str) -> List[str]:
    """List all metric names that belong to a given *category*.

    Args:
        category_name (str): Exact name of the category to inspect (case-insensitive).

    Returns:
        List[str]: Alphabetically-sorted list of metric names that belong to
            *category_name*.  If the category does not exist, an empty list is
            returned.
    """
    return list_metric_names_in_category(category_name)


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years for which *metric_name* has recorded data.

    Args:
        metric_name (str): Name of the metric (case-insensitive).

    Returns:
        List[int]: Ascending list of fiscal years with data for the metric.
    """
    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_value_for_year_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for a specific *year*.

    Args:
        metric_name (str): Metric to query (case-insensitive).
        year (int): Fiscal year of interest, e.g. ``2018``.

    Returns:
        float: Stored value.  When either the metric or the year is missing the
            function returns ``0.0`` so that a JSON-serialisable primitive is
            always produced.
    """
    value = get_metric_value_for_year(metric_name, year)
    return 0.0 if value is None else value

###############################################################################
# Supplementary / distraction tools – not strictly needed for the best plan
###############################################################################


@_make_tool
def describe_metric_tool(metric_name: str) -> Optional[str]:
    """Return the free-text *description* attached to *metric_name*.

    Args:
        metric_name (str): Metric whose description you would like to read.

    Returns:
        Optional[str]: Description if present; otherwise ``None``.
    """
    return describe_metric(metric_name)


@_make_tool
def get_currency_for_metric_tool(metric_name: str) -> Optional[str]:
    """Return the currency *symbol* associated with *metric_name*.

    Args:
        metric_name (str): Metric whose currency symbol is requested.

    Returns:
        Optional[str]: Currency symbol (e.g. ``"$"``) or ``None`` if absent.
    """
    return get_currency_for_metric(metric_name)


@_make_tool
def get_random_footnote_tool(metric_name: str) -> Optional[str]:
    """Retrieve a random *footnote* attached to *metric_name*.

    Args:
        metric_name (str): Metric for which a footnote should be retrieved.

    Returns:
        Optional[str]: One footnote string if any exist; otherwise ``None``.
    """
    return get_random_footnote(metric_name)

###############################################################################
# Public list imported by `agent_runner.py`
###############################################################################

TOOLS = [
    list_categories_tool,
    list_metric_names_in_category_tool,
    list_years_for_metric_tool,
    get_metric_value_for_year_tool,
    describe_metric_tool,
    get_currency_for_metric_tool,
    get_random_footnote_tool,
]
