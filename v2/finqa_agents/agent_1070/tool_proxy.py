from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in ``tools_augmented.py`` as
*smolagents*-compatible tools so that **agent_runner.py** can import and use
them.  Every helper is wrapped with ``@smolagents.tools.tool`` which converts
a ordinary Python callable into a *Tool* object that an LLM-driven agent can
invoke through the function-calling interface.

IMPORTANT – Docstrings
----------------------
`smolagents` inspects a function's docstring to build the JSON schema that is
sent to the model.  Therefore **every parameter as well as the return value
must be documented** inside an "Args:" / "Returns:" section.  If even a single
parameter is missing, the library raises a ``DocstringParsingException`` at
import-time (as seen in the traceback that motivated this patch).
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_continents,
    list_metrics,
    get_available_fiscal_years,
    get_metric_for_continent_and_year,
    get_worldwide_total_for_year,
    calculate_percentage,
    compare_metric_between_years,
    get_metric_for_year_across_continents,
)

###############################################################################
# Core tools that the agent is expected to use
###############################################################################


@_make_tool
def list_all_continents_tool() -> List[str]:
    """Return all canonical continent names present in the database.

    Args:
    Returns:
        List[str]: A list such as ``["The Americas", "Europe", ...]``.
    """

    return list_all_continents()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return the set of metric names that can be queried.

    Args:
    Returns:
        List[str]: Metric identifiers (e.g. ``["doors", "revenue", ...]``).
    """

    return list_metrics()


@_make_tool
def get_available_fiscal_years_tool() -> List[int]:
    """Return fiscal years for which *any* metric data exists.

    Args:
    Returns:
        List[int]: Four-digit fiscal years available in the dataset.
    """

    return get_available_fiscal_years()


@_make_tool
def get_metric_for_continent_and_year_tool(continent: str, fiscal_year: int, metric: str) -> float:
    """Return the numeric *metric_value* for (continent, fiscal_year, metric).

    Args:
        continent: Canonical continent name, e.g. ``"The Americas"``.
        fiscal_year: Four-digit fiscal year, e.g. ``2012``.
        metric: Metric name such as ``"doors"`` or ``"revenue"``.

    Returns:
        float: The requested metric value.  For ``metric='doors'`` this is an
        integer-like float (e.g. ``6587.0``).
    """

    return get_metric_for_continent_and_year(continent, fiscal_year, metric)


@_make_tool
def get_worldwide_total_for_year_tool(fiscal_year: int, metric: str) -> float:
    """Return the worldwide total for the specified metric and fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. ``2012``).
        metric: Metric name (e.g. ``"doors"``).

    Returns:
        float: Worldwide total for the requested metric in the given year.
    """

    return get_worldwide_total_for_year(fiscal_year, metric)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Express *part / whole* as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places in the output.  ``0`` (default)
            rounds to the nearest integer percentage.

    Returns:
        str: Percentage string like ``"60%"`` or ``"60.25%"`` depending on
        *decimals*.
    """

    return calculate_percentage(part, whole, decimals=decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def compare_metric_between_years_tool(continent: str, metric: str, year_1: int, year_2: int) -> float:
    """Return the absolute difference of a metric for a continent between two years.

    Args:
        continent: Continent name.
        metric: Metric name.
        year_1: First fiscal year (baseline).
        year_2: Second fiscal year (comparison).

    Returns:
        float: ``metric_value(year_2) - metric_value(year_1)``.
    """

    return compare_metric_between_years(continent, metric, year_1, year_2)


@_make_tool
def get_metric_for_year_across_continents_tool(fiscal_year: int, metric: str) -> List[Tuple[str, float]]:
    """Return ``(continent_name, value)`` for *all* continents for the given year/metric.

    Args:
        fiscal_year: Four-digit fiscal year.
        metric: Metric name to retrieve.

    Returns:
        List[Tuple[str, float]]: List of ``(continent, metric_value)`` tuples
        sorted alphabetically by continent name.
    """

    return get_metric_for_year_across_continents(fiscal_year, metric)

###############################################################################
# Export the list of Tool objects expected by agent_runner.py
###############################################################################

TOOLS = [
    list_all_continents_tool,
    list_metrics_tool,
    get_available_fiscal_years_tool,
    get_metric_for_continent_and_year_tool,
    get_worldwide_total_for_year_tool,
    calculate_percentage_tool,
    compare_metric_between_years_tool,
    get_metric_for_year_across_continents_tool,
]
