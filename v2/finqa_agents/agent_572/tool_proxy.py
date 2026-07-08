from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A minimal *adapter layer* that exposes the public helpers in
``tools_augmented.py`` as callable **smolagents** tools.  Each wrapper is
annotated with `@smolagents.tools.tool`, and every *argument* is explicitly
listed in the doc-string so that ``smolagents`` can build a valid JSON schema
for function-calling LLMs.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metrics,
    lookup_metric_id,
    get_metric_value_by_id,
    get_delta_between_years,
    get_unit_conversion_factor_to_million,
    convert_value,
    get_random_fact_about_operating_expenses,
)

###############################################################################
# Primary, task-relevant tools ------------------------------------------------
###############################################################################


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every metric name available in the synthetic-finance database.

    Returns:
        List[str]: Alphabetically sorted metric names such as
        ``["assets_under_management", "investment_advisory_revenue", ...]``.
    """

    return list_all_metrics()


@_make_tool
def lookup_metric_id_tool(metric_name: str) -> int:
    """Translate a *human-readable* metric label to its internal numeric ID.

    Args:
        metric_name (str): Exact name returned by
            :pyfunc:`list_all_metrics_tool`, for example
            ``"investment_advisory_revenue"``.

    Returns:
        int: Primary-key ID for the metric inside the SQLite database.
    """

    return lookup_metric_id(metric_name)


@_make_tool
def get_metric_value_by_id_tool(year: int, metric_id: int) -> Tuple[float, str]:
    """Fetch the recorded value and its unit for a *metric* in a given *year*.

    Args:
        year (int): Calendar year (e.g. ``2008``).
        metric_id (int): Numeric ID obtained from
            :pyfunc:`lookup_metric_id_tool`.

    Returns:
        Tuple[float, str]: ``(value, unit_name)`` where *unit_name* is either
        ``"million"`` or ``"billion"``.
    """

    return get_metric_value_by_id(year, metric_id)


@_make_tool
def get_delta_between_years_tool(
    metric_id: int, from_year: int, to_year: int
) -> Tuple[float, str]:
    """Return the absolute change for *metric_id* between two years.

    The arithmetic is defined as ``delta = value_in_to_year − value_in_from_year``.

    Args:
        metric_id (int): Numeric ID of the metric.
        from_year (int): Earlier calendar year.
        to_year (int): Later calendar year.

    Returns:
        Tuple[float, str]: ``(delta_value, unit_name)``.  A *negative* delta
        means the metric decreased in *to_year* relative to *from_year*.
    """

    return get_delta_between_years(metric_id, from_year, to_year)


@_make_tool
def get_unit_conversion_factor_to_million_tool(unit_name: str) -> Optional[float]:
    """Multiplier that converts *unit_name* into **millions** of USD.

    Args:
        unit_name (str): Either ``"million"`` or ``"billion"``.  Passing a
            non-monetary unit such as ``"percent"`` returns ``None``.

    Returns:
        Optional[float]: Conversion multiplier, or ``None`` if conversion is
        undefined.
    """

    return get_unit_conversion_factor_to_million(unit_name)


@_make_tool
def convert_value_tool(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *value* between supported units.

    Args:
        value (float): Numeric amount to convert.
        from_unit (str): Source unit (``"million"`` or ``"billion"``).
        to_unit (str): Target unit (``"million"`` or ``"billion"``).

    Returns:
        float: Converted value expressed in *to_unit*.
    """

    return convert_value(value, from_unit, to_unit)

###############################################################################
# Distraction / supplementary tool -------------------------------------------
###############################################################################


@_make_tool
def get_random_fact_about_operating_expenses_tool(year: int) -> str:
    """Return an anecdotal sentence about operating expenses for *year*.

    Args:
        year (int): Calendar year of interest.

    Returns:
        str: Light-weight narrative about operating expenses.  This tool is not
        required for solving the primary task and exists only to add noise.
    """

    return get_random_fact_about_operating_expenses(year)

###############################################################################
# Aggregated list consumed by ``agent_runner.py`` -----------------------------
###############################################################################

TOOLS = [
    list_all_metrics_tool,
    lookup_metric_id_tool,
    get_metric_value_by_id_tool,
    get_delta_between_years_tool,
    get_unit_conversion_factor_to_million_tool,
    convert_value_tool,
    get_random_fact_about_operating_expenses_tool,
]