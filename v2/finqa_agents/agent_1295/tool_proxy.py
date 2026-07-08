from __future__ import annotations
"""tool_proxy.py – wraps public helpers from *tools_augmented.py* so that
they can be called via the *smolagents* tool-calling interface.

The *smolagents* JSON schema generator is rather opinionated – it requires
Google-style docstrings with explicit "Args:" / "Returns:" sections for every
parameter and for the return value.  The previous version used *NumPy* style
headings ("Parameters", "Returns"), which the library failed to parse.  All
wrappers below therefore follow the **Google style** to satisfy the parser.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (real logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segment_aliases,
    resolve_segment_alias,
    list_balance_types,
    get_balance_value,
    convert_unit,
    calculate_percentage_change,
    format_as_percentage,
    get_available_years_for_segment,
)

###############################################################################
#                                   WRAPPERS                                  #
###############################################################################


@_make_tool
def list_segment_aliases_tool() -> Dict[str, str]:
    """Return a mapping of every textual alias to its canonical segment name.

    Returns:
        Dict[str, str]: Dict such as ``{"Integrated Agency": "IAN", "CMG": "CMG"}``.
    """

    return list_segment_aliases()


@_make_tool
def resolve_segment_alias_tool(alias: str) -> str:  # noqa: D401
    """Resolve *alias* (case-insensitive) to the canonical three-letter code.

    Args:
        alias (str): Any known segment alias – e.g. ``"Constituency MG"`` or
            ``"cmg"``.

    Returns:
        str: The canonical segment code, e.g. ``"CMG"``.
    """

    return resolve_segment_alias(alias)


@_make_tool
def list_balance_types_tool() -> List[str]:
    """List all balance types stored in the synthetic database.

    Returns:
        List[str]: For example ``["cash", "goodwill", "intangibles", …]``.
    """

    return list_balance_types()


@_make_tool
def get_balance_value_tool(
    segment_identifier: str,
    year: int,
    balance_type: str,
) -> Tuple[float, str]:
    """Return a numeric balance and its unit for the requested criteria.

    Args:
        segment_identifier (str): Canonical three-letter segment code **or** any
            registered alias.
        year (int): Fiscal year (e.g. ``2009``).
        balance_type (str): Balance category, for example ``"goodwill"``.

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is usually
            ``"millions"`` or ``"thousands"``.
    """

    return get_balance_value(segment_identifier, year, balance_type)


@_make_tool
def convert_unit_tool(
    amount: float,
    from_unit: str,
    to_unit: str = "millions",
) -> float:
    """Convert *amount* from ``from_unit`` to ``to_unit``.

    Args:
        amount (float): Original numeric value.
        from_unit (str): Current unit – supported: ``"thousands"`` or
            ``"millions"``.
        to_unit (str, optional): Desired target unit. Defaults to ``"millions"``.

    Returns:
        float: The converted value expressed in ``to_unit``.
    """

    return convert_unit(amount, from_unit, to_unit)


@_make_tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> float:
    """Compute the percentage *decrease* from *original_value* to *new_value*.

    Args:
        original_value (float): Starting value.
        new_value (float): Ending value.

    Returns:
        float: Positive → decrease, negative → increase.
    """

    return calculate_percentage_change(original_value, new_value)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:
    """Pretty-print *value* as a percentage string.

    Args:
        value (float): Numeric percentage, e.g. ``1.4667``.
        decimals (int, optional): Number of decimal places to keep. Defaults
            to ``2``.

    Returns:
        str: A string such as ``"1.47%"``.
    """

    return format_as_percentage(value, decimals)


@_make_tool
def get_available_years_for_segment_tool(
    segment_identifier: str,
    balance_type: str = "goodwill",
) -> List[int]:
    """Show which fiscal years have data for a given segment & balance type.

    Args:
        segment_identifier (str): Canonical code or alias.
        balance_type (str, optional): Balance category to filter on. Defaults
            to ``"goodwill"``.

    Returns:
        List[int]: Sorted list of years that contain at least one record.
    """

    return get_available_years_for_segment(segment_identifier, balance_type)

###############################################################################
#                            TOOL REGISTRY (export)                           #
###############################################################################

TOOLS = [
    list_segment_aliases_tool,
    resolve_segment_alias_tool,
    list_balance_types_tool,
    get_balance_value_tool,
    convert_unit_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    get_available_years_for_segment_tool,
]

__all__ = ["TOOLS"]