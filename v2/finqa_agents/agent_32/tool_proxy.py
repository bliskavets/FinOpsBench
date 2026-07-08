from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain helper functions defined in ``tools_augmented.py`` as
smolagents-compatible tools so that ``agent_runner.py`` can import and use
them.  Each wrapper is decorated with ``@_make_tool`` which registers the
function (together with a JSON schema automatically derived from its
*docstring*) for tool-calling LLMs.

The public list ``TOOLS`` is what ``agent_runner.py`` expects.
"""

from typing import List

from tools_augmented import (
    list_fee_categories as _list_fee_categories,
    get_fee_components as _get_fee_components,
    get_fee_component_amount as _get_fee_component_amount,
    convert_value as _convert_value,
    get_total_expenses as _get_total_expenses,
)

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Wrapped helpers (now proper *smolagents* tools)
# ---------------------------------------------------------------------------


@_make_tool
def list_fee_categories_tool() -> List[str]:
    """Return every unique fee category recorded in the finance database.

    Returns:
        A list of category names sorted alphabetically.  Example::

            ["construction_and_development", "leasing", "management", ...]
    """

    return _list_fee_categories()


@_make_tool
def get_fee_components_tool(year: int, category: str) -> List[str]:
    """Return the *component* labels that make up a fee **category** in a **year**.

    Args:
        year: Fiscal/calendar year of interest (e.g. ``2016``).
        category: Name of the fee category (e.g. ``"management"``).

    Returns:
        A list of component labels sorted alphabetically.  Example::

            ["base", "bonus"]
    """

    return _get_fee_components(year, category)


@_make_tool
def get_fee_component_amount_tool(year: int, category: str, component: str) -> float:
    """Return the monetary amount for **one** fee component (in millions USD).

    Args:
        year: Fiscal year (e.g. ``2016``).
        category: Fee category (e.g. ``"leasing"``).
        component: Component label obtained from :pyfunc:`get_fee_components_tool`.

    Returns:
        The component amount expressed in *millions* of dollars.  If the
        specified combination is missing the function returns ``0.0`` so that
        downstream arithmetic remains robust.
    """

    amt = _get_fee_component_amount(year, category, component)
    return 0.0 if amt is None else amt


@_make_tool
def convert_value_tool(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary **value** between supported units.

    Args:
        value: Numeric amount to convert.
        from_unit: The unit in which *value* is currently expressed (e.g. ``"thousand"``).
        to_unit: The desired output unit (e.g. ``"million"``).

    Returns:
        The converted value expressed in *to_unit*.  If either unit is unknown
        the input *value* is returned unchanged.
    """

    converted = _convert_value(value, from_unit, to_unit)
    return value if converted is None else converted


@_make_tool
def get_total_expenses_tool(year: int) -> float:
    """Return total *expenses* (in millions USD) for a given **year**.

    Args:
        year: Fiscal year for which expenses should be retrieved.

    Returns:
        Total expenses expressed in millions of dollars.  If the information is
        unavailable the function returns ``0.0``.
    """

    amt = _get_total_expenses(year)
    return 0.0 if amt is None else amt


# ---------------------------------------------------------------------------
# Tool registry expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_fee_categories_tool,
    get_fee_components_tool,
    get_fee_component_amount_tool,
    convert_value_tool,
    get_total_expenses_tool,  # decoy
]

__all__ = ["TOOLS"]