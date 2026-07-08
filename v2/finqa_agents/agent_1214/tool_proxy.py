from __future__ import annotations

"""tool_proxy.py
────────────────────────────────────────────────────────────────────────────
Expose smolagents-compatible **tools** that wrap the helper functions in
``tools_augmented.py``.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that a ``ToolCallingAgent`` can discover the
function signature and docstring, auto-generate a JSON schema and invoke the
function at run-time.

The docstrings must follow the *Google / NumPy* style that **smolagents**’s
parser expects – every argument appearing in the function signature **must**
have a description under an ``Args:`` section, and the return value under a
``Returns:`` section.  Failure to do so will raise a
``DocstringParsingException`` at import time (which is what happened in the
traceback shown in the prompt).

The public variable ``TOOLS`` – a list containing all wrapped‐tool callables –
is what ``agent_runner.py`` imports and passes to the ``ToolCallingAgent``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_all_plan_names,
    get_activity_ids_by_plan_and_type,
    get_units_string_by_activity_id,
    get_fair_value_string_by_activity_id,
    parse_absolute_thousand_units,
    parse_fair_value_as_float,
    compute_total_value,
    format_to_two_decimals,
)

###############################################################################
# Wrapper functions – each helper gets a thin, richly-documented facade        #
###############################################################################


@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return the alphabetically sorted list of stock-compensation plan names.

    Args:
        None

    Returns:
        list[str]: Every plan name stored in the ``plans`` table, sorted in
        ascending order (e.g., ``["Deferred Stock Unit Plan", ...]``).
    """

    return list_all_plan_names()


@_make_tool
def get_activity_ids_by_plan_and_type_tool(plan_name: str, activity_type: str) -> List[Dict]:
    """Return *activity* identifiers that match a given plan and activity type.

    Args:
        plan_name (str): The exact name of the plan (for example,
            ``"Deferred Stock Unit Plan"``).
        activity_type (str): The row category – typically one of
            ``"granted"``, ``"vested"``, ``"forfeited"`` or
            ``"non-vested at beginning/end of year"``.

    Returns:
        list[dict]: A list in which each element looks like
        ``{"activity_id": int, "disclosure_year": int}``.  The list is ordered
        with the most-recent ``disclosure_year`` first.
    """

    return get_activity_ids_by_plan_and_type(plan_name, activity_type)


@_make_tool
def get_units_string_by_activity_id_tool(activity_id: int) -> str:
    """Fetch the raw *units* disclosure string for a particular activity.

    Args:
        activity_id (int): Primary-key value from the ``plan_activity`` table.

    Returns:
        str: Raw text representing the number of units (in thousands), e.g.
        ``"-3 ( 3 )"``.
    """

    return get_units_string_by_activity_id(activity_id)


@_make_tool
def get_fair_value_string_by_activity_id_tool(activity_id: int) -> str:
    """Fetch the raw *fair-value* disclosure string for a particular activity.

    Args:
        activity_id (int): Primary-key value from the ``plan_activity`` table.

    Returns:
        str: Raw text representing the weighted-average grant-date fair value,
        e.g. ``"28.99"`` or ``"$ 2014"``.
    """

    return get_fair_value_string_by_activity_id(activity_id)


@_make_tool
def parse_absolute_thousand_units_tool(units_string: str) -> int:
    """Convert a raw *units* string to an absolute integer value.

    Args:
        units_string (str): Disclosure text (for example, ``"-306 ( 306 )"``).

    Returns:
        int: Absolute number of units expressed in *thousands* (e.g., ``306``).
    """

    return parse_absolute_thousand_units(units_string)


@_make_tool
def parse_fair_value_as_float_tool(fair_value_string: str) -> float:
    """Extract the numeric fair-value figure from a raw disclosure string.

    Args:
        fair_value_string (str): Disclosure text such as ``"28.99"`` or
            ``"$ 2014"``.

    Returns:
        float: The fair value per unit as a floating-point number.
    """

    return parse_fair_value_as_float(fair_value_string)


@_make_tool
def compute_total_value_tool(units_thousands: int, fair_value_per_unit: float) -> float:
    """Compute the monetary total for an activity.

    Args:
        units_thousands (int): Quantity of units (in thousands).
        fair_value_per_unit (float): Weighted-average grant-date fair value per
            unit.

    Returns:
        float: The product ``units_thousands × fair_value_per_unit``.
    """

    return compute_total_value(units_thousands, fair_value_per_unit)


@_make_tool
def format_to_two_decimals_tool(value: float) -> str:
    """Round *value* to exactly two decimal places.

    Args:
        value (float): Numeric value to format.

    Returns:
        str: The value rendered with two decimal places (e.g., ``"86.97"``).
    """

    return format_to_two_decimals(value)


###############################################################################
# Public export expected by ``agent_runner.py``                               #
###############################################################################

TOOLS = [
    list_all_plan_names_tool,
    get_activity_ids_by_plan_and_type_tool,
    get_units_string_by_activity_id_tool,
    get_fair_value_string_by_activity_id_tool,
    parse_absolute_thousand_units_tool,
    parse_fair_value_as_float_tool,
    compute_total_value_tool,
    format_to_two_decimals_tool,
]
