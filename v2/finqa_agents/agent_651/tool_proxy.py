from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin shim that exposes the *domain* helpers implemented in ``tools_augmented.py``
as proper *smolagents* tools.  Each wrapper contains a fully-fledged docstring so
that ``smolagents`` can auto-generate the JSON schema required for tool calling.
"""

from typing import List

from tools_augmented import (
    list_metric_codes,
    get_metric_id,
    get_raw_metric_value,
    get_unit_code_for_metric_value,
    convert_unit,
    calculate_percent_change,
    get_metric_value_in_millions,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Primary tools – actually needed to solve the DE@R percentage-change task
###############################################################################


@_make_tool
def list_metric_codes_tool() -> List[str]:
    """Return all *metric_code* strings available in the catalogue.

    Returns:
        List[str]: A lexicographically-sorted list of codes, e.g. ::
            ["average_dear", "end_of_period_dear", ...]
    """

    return list_metric_codes()


@_make_tool
def get_metric_id_tool(metric_code: str) -> int:
    """Translate a metric *code* (e.g. ``"average_dear"``) into its numeric id.

    Args:
        metric_code: Human-readable metric identifier found in the catalogue.

    Returns:
        The *metric_id* integer that uniquely identifies the metric in the DB.
    """

    return get_metric_id(metric_code)


@_make_tool
def get_raw_metric_value_tool(metric_id: int, fiscal_year: int) -> float:
    """Retrieve the *raw* numeric amount stored for the metric/year pair.

    Args:
        metric_id: Numeric identifier obtained via :pyfunc:`get_metric_id_tool`.
        fiscal_year: Four-digit fiscal year, e.g. ``2002``.

    Returns:
        float: Value exactly as stored in the DB (no unit conversion applied).
    """

    return get_raw_metric_value(metric_id, fiscal_year)


@_make_tool
def get_unit_code_for_metric_value_tool(metric_id: int, fiscal_year: int) -> str:
    """Return the *unit_code* (``"USD"``, ``"USD_MILLIONS"``…) for the value.

    Args:
        metric_id: Numeric metric identifier.
        fiscal_year: Year to which the value pertains.

    Returns:
        The unit code associated with the stored value.
    """

    return get_unit_code_for_metric_value(metric_id, fiscal_year)


@_make_tool
def convert_unit_tool(value: float, from_unit_code: str, to_unit_code: str) -> float:
    """Convert *value* from ``from_unit_code`` to ``to_unit_code``.

    Args:
        value: Numeric amount to convert.
        from_unit_code: Unit in which *value* is currently expressed.
        to_unit_code: Desired target unit.

    Returns:
        float: *value* expressed in *to_unit_code*.
    """

    return convert_unit(value, from_unit_code, to_unit_code)


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float, precision: int = 1) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Value to compare against *old_value*.
        precision: Number of decimal places to which the result is rounded.

    Returns:
        float: Percentage change rounded to *precision* places.
    """

    return calculate_percent_change(old_value, new_value, precision)


###############################################################################
# Convenience / optional shortcut – not required but useful
###############################################################################


@_make_tool
def get_metric_value_in_millions_tool(metric_code: str, fiscal_year: int) -> float:
    """Return the specified metric value in *USD millions* in a single hop.

    Args:
        metric_code: Metric code such as ``"average_dear"``.
        fiscal_year: Fiscal year of interest.

    Returns:
        float: Value converted to millions of US dollars.
    """

    return get_metric_value_in_millions(metric_code, fiscal_year)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_metric_codes_tool,
    get_metric_id_tool,
    get_raw_metric_value_tool,
    get_unit_code_for_metric_value_tool,
    convert_unit_tool,
    calculate_percent_change_tool,
    get_metric_value_in_millions_tool,
]
