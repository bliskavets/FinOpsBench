from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helpers contained in *tools_augmented.py* as
`smo lagents`-compatible tools so that *agent_runner.py* can import a single
``TOOLS`` list and hand it over to ``ToolCallingAgent``.

Every wrapper function decorated with ``@_make_tool`` **must** have a
fully-specified docstring (Google style) so that *smolagents* can convert the
Python signature into the JSON schema that underpins the function-calling
API of modern chat models.  In particular, *all* parameters have to be
explained under an ``Args:`` section; otherwise the library raises a
``DocstringParsingException`` – exactly the error we just fixed.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    get_year_id,
    list_component_types,
    get_component_amount,
    calculate_percentage_change,
)

###############################################################################
# smolagents tool wrappers with fully-specified docstrings
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the synthetic database.

    Args:
    Returns:
        A list of fiscal years in ascending order, e.g. ``[2014, 2015, 2016]``.
    """

    return list_fiscal_years()


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:  # noqa: D401 – simple wrapper
    """Translate a calendar year to its internal surrogate key.

    Args:
        fiscal_year: The human-readable fiscal year (e.g., ``2017``).

    Returns:
        The integer primary-key value used inside the database tables.  Other
        helper tools expect this *year_id* rather than the plain year number.
    """

    return get_year_id(fiscal_year)


@_make_tool
def list_component_types_tool(year_id: int) -> List[str]:
    """List all component names that exist for the selected year.

    Args:
        year_id: Surrogate key obtained from :pyfunc:`get_year_id_tool`.

    Returns:
        A sorted list of component names, e.g. ``["balance_end_of_year", "settlements", ...]``.
    """

    return list_component_types(year_id)


@_make_tool
def get_component_amount_tool(year_id: int, component_type: str) -> float:
    """Fetch the numeric amount (in millions USD) for a component of a year.

    Args:
        year_id: Surrogate key of the desired fiscal year (see
            :pyfunc:`get_year_id_tool`).
        component_type: Name of the component to retrieve – for example
            ``"balance_end_of_year"``.

    Returns:
        The requested amount expressed in *millions* of U.S. dollars.
    """

    return get_component_amount(year_id, component_type)


@_make_tool
def calculate_percentage_change_tool(
    new_value: float, old_value: float, round_to: int = 1
) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The value for the newer period (numerator).
        old_value: The value for the older period (denominator).
        round_to: Number of decimal places to round the final percentage to.
            Defaults to ``1`` (i.e., one decimal place).

    Returns:
        The rounded percentage change (positive for an increase, negative for a
        decrease).
    """

    return calculate_percentage_change(new_value, old_value, round_to)


###############################################################################
# Public export – list of tool callables consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    get_year_id_tool,
    list_component_types_tool,
    get_component_amount_tool,
    calculate_percentage_change_tool,
]
