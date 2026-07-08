from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* that exposes the public callables found in
``tools_augmented.py`` as *smolagents* ``Tool`` objects so that the
``agent_runner.py`` script can construct a ``ToolCallingAgent`` with no
knowledge of the underlying implementation details.

Each helper from *tools_augmented* is wrapped with the
``@smolagents.tools.tool`` decorator (aliased here as ``_make_tool``).
The decorator converts the plain Python function into a ``Tool`` instance
containing the JSON schema metadata required by *smolagents*.

Finally, we publish a top-level list called ``TOOLS`` that contains every
wrapped tool object.  The ordering of items in the list exactly mirrors
that in the original module so that any implicit ordering expectations
are preserved.
"""

from typing import Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compute_percentage_change,
    compute_percentage_change_for_movement,
    get_acquisition_details,
    get_absolute_amount_for_movement,
    get_movement_type_id,
    get_reductions_series,
    get_tax_credit_carryforward,
    list_all_movement_types,
)

###############################################################################
# Primary (task-relevant) tools                                                #
###############################################################################


@_make_tool
def get_movement_type_id_tool(movement_name: str) -> int:  # noqa: D401
    """Return the internal numeric *type_id* for ``movement_name``.

    Args:
        movement_name: Human-readable movement category (e.g. ``"reductions"``).

    Returns:
        The integer identifier associated with *movement_name*.
    """

    return get_movement_type_id(movement_name)


@_make_tool
def get_absolute_amount_for_movement_tool(year: int, movement_name: str) -> float:  # noqa: D401,E501
    """Fetch the *absolute* dollar amount for a movement in a given year.

    Args:
        year: Fiscal year of interest (e.g. ``2016``).
        movement_name: Movement name (case-insensitive).

    Returns:
        The absolute (always positive) value recorded for the movement.
    """

    return get_absolute_amount_for_movement(year, movement_name)


@_make_tool
def compute_percentage_change_tool(original_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Compute percent change from *original_value* to *new_value*.

    Args:
        original_value: Starting value.
        new_value: Ending value.

    Returns:
        Percentage change expressed as a float (positive ⇒ increase).
    """

    return compute_percentage_change(original_value, new_value)


@_make_tool
def get_reductions_series_tool(start_year: int, end_year: int) -> Dict[int, float]:  # noqa: D401,E501
    """Return a mapping ``{year: reductions_amount}`` for the interval.

    Args:
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).

    Returns:
        Dictionary of absolute reduction amounts for each year.
    """

    return get_reductions_series(start_year, end_year)


@_make_tool
def compute_percentage_change_for_movement_tool(
    movement_name: str, start_year: int, end_year: int
) -> float:  # noqa: D401,E501
    """Wrapper that returns the percent change for a movement between years.

    Args:
        movement_name: Movement category.
        start_year: Base fiscal year.
        end_year: Comparison fiscal year.

    Returns:
        Percentage change for *movement_name* from *start_year* → *end_year*.
    """

    return compute_percentage_change_for_movement(movement_name, start_year, end_year)

###############################################################################
# Auxiliary / distraction tools                                               #
###############################################################################


@_make_tool
def list_all_movement_types_tool() -> List[str]:  # noqa: D401
    """List every distinct movement type present in the database.

    Returns:
        Alphabetically sorted list of movement names.
    """

    return list_all_movement_types()


@_make_tool
def get_acquisition_details_tool(company_name: str) -> Optional[Tuple[int, float]]:  # noqa: D401,E501
    """Return ``(fiscal_year, purchase_price)`` for an acquisition target.

    Args:
        company_name: Name of the acquisition target.

    Returns:
        Tuple of fiscal year and purchase price if found, otherwise ``None``.
    """

    return get_acquisition_details(company_name)


@_make_tool
def get_tax_credit_carryforward_tool(year: int) -> float:  # noqa: D401
    """Return the amount of state tax-credit carry-forwards for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Dollar amount of carry-forwards recorded for the year.
    """

    return get_tax_credit_carryforward(year)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    get_movement_type_id_tool,
    get_absolute_amount_for_movement_tool,
    compute_percentage_change_tool,
    get_reductions_series_tool,
    compute_percentage_change_for_movement_tool,
    list_all_movement_types_tool,
    get_acquisition_details_tool,
    get_tax_credit_carryforward_tool,
]
