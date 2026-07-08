from __future__ import annotations

"""tool_proxy.py

This module exposes *wrapper* functions around the primitives defined in
`tools_augmented.py`.  Each wrapper is decorated with
`smolagents.tools.tool` so that the *smolagents* runtime can auto-generate
JSON schemas and call them via function-calling.

The wrappers keep a one-to-one mapping with the underlying domain helpers.
`TOOLS` – a list of the wrapped callables – is what `agent_runner.py`
imports and feeds into `ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_measurement_types,
    get_measurement_type_id,
    list_years_for_measurement,
    get_latest_two_years,
    get_measurement_value,
    compute_percentage_change,
    get_year_over_year_change,
    get_average_measurement,
    get_var_99_for_year,
)

###############################################################################
#                          ░░░   W R A P P E R S   ░░░                       #
###############################################################################


@_make_tool
def list_measurement_types_tool() -> List[str]:
    """Return all measurement-type names stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list of measurement names such as
            ``"DVA_SENSITIVITY_1BP"``.
    """

    return list_measurement_types()


@_make_tool
def get_measurement_type_id_tool(measurement_name: str) -> int:
    """Resolve a human-readable measurement name to its internal identifier.

    Args:
        measurement_name (str): A value returned from
            :func:`list_measurement_types_tool`, e.g. ``"DVA_SENSITIVITY_1BP"``.

    Returns:
        int: Primary-key identifier of that measurement inside the database.
    """

    return get_measurement_type_id(measurement_name)


@_make_tool
def list_years_for_measurement_tool(measurement_name: str) -> List[int]:
    """List calendar years that have data for *measurement_name*.

    Args:
        measurement_name (str): Any valid measurement name (see
            :func:`list_measurement_types_tool`).

    Returns:
        List[int]: Years in ascending order – e.g. ``[2009, 2010, 2011]``.
    """

    return list_years_for_measurement(measurement_name)


@_make_tool
def get_latest_two_years_tool(measurement_name: str) -> Tuple[int, int]:
    """Return the two most-recent consecutive years with data.

    Args:
        measurement_name (str): Measurement name whose history we inspect.

    Returns:
        Tuple[int, int]: ``(previous_year, latest_year)``.
    """

    return get_latest_two_years(measurement_name)


@_make_tool
def get_measurement_value_tool(measurement_name: str, year: int) -> float:
    """Fetch the numeric value (in millions) for the given measurement and year.

    Args:
        measurement_name (str): Measurement identifier.
        year (int): Calendar year (e.g. ``2012``).

    Returns:
        float: Value expressed in millions of USD.
    """

    return get_measurement_value(measurement_name, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, precision: int = 2) -> str:
    """Return the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): Updated value.
        precision (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted percentage string, e.g. ``"-2.86%"``.
    """

    return compute_percentage_change(old_value, new_value, precision)


@_make_tool
def get_year_over_year_change_tool(measurement_name: str) -> str:
    """Convenience helper that returns YoY % change for the latest two years.

    Args:
        measurement_name (str): Measurement identifier.

    Returns:
        str: Formatted YoY percentage change.
    """

    return get_year_over_year_change(measurement_name)


# -------------------------  Supplementary / decoy tools --------------------


@_make_tool
def get_average_measurement_tool(measurement_name: str) -> float:
    """Return the historical average value for *measurement_name*.

    Args:
        measurement_name (str): Measurement identifier.

    Returns:
        float: Average value in millions.
    """

    return get_average_measurement(measurement_name)


@_make_tool
def get_var_99_for_year_tool(year: int) -> float:
    """Return an unrelated 1-day 99 % VaR figure (decoy).

    Args:
        year (int): Calendar year.

    Returns:
        float: VaR value in millions.
    """

    return get_var_99_for_year(year)


###############################################################################
#                                 R E G I S T R Y                            #
###############################################################################

TOOLS = [
    list_measurement_types_tool,
    get_measurement_type_id_tool,
    list_years_for_measurement_tool,
    get_latest_two_years_tool,
    get_measurement_value_tool,
    compute_percentage_change_tool,
    get_year_over_year_change_tool,
    # Decoys / extras ↓
    get_average_measurement_tool,
    get_var_99_for_year_tool,
]
