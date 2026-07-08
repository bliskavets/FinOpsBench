from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This module acts as the *glue* between the low-level helper functions living in
``tools_augmented.py`` and the HuggingFace *smolagents* runtime used in
``agent_runner.py``.

Each public helper is wrapped with ``@_make_tool`` so that smolagents can
build the JSON schema it needs for structured tool-calling.  The collection of
wrapped callables is then exposed via the *mandatory* ``TOOLS`` list, which
``agent_runner.py`` imports and feeds into the ``ToolCallingAgent``.
"""

from typing import List, Tuple, Union

from tools_augmented import (
    get_company_id,
    get_line_item_id,
    fetch_amount,
    list_available_years,
    calculate_difference,
    calculate_percentage_change,
    get_top_n_line_items,
)

from smolagents.tools import tool as _make_tool

################################################################################
# Core wrappers – These are the *useful* utilities required to solve the task #
################################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the **internal numeric identifier** for ``company_name``.

    Args:
        company_name: Exact company name stored in the database
          (e.g. "Adobe Systems Incorporated").

    Returns:
        Integer primary-key that uniquely identifies the company.
    """
    return get_company_id(company_name)


@_make_tool
def get_line_item_id_tool(line_item_name: str) -> int:
    """Return the **internal numeric identifier** for ``line_item_name``.

    Args:
        line_item_name: Financial-statement line-item label
          (e.g. "Other Assets").

    Returns:
        Integer primary-key of the requested line item.
    """
    return get_line_item_id(line_item_name)


@_make_tool
def fetch_amount_tool(company_id: int, line_item_id: int, fiscal_year: int) -> float:
    """Fetch the stored amount (in *thousands* of USD) from the synthetic DB.

    Args:
        company_id: Numeric company identifier (see ``get_company_id_tool``).
        line_item_id: Numeric line-item identifier (see ``get_line_item_id_tool``).
        fiscal_year: Four-digit fiscal year (e.g. ``2009``).

    Returns:
        Amount expressed in thousands of USD.
    """
    return fetch_amount(company_id, line_item_id, fiscal_year)


@_make_tool
def list_available_years_tool(company_name: str, line_item_name: str) -> List[int]:
    """List every fiscal year available for the specified company / line item.

    Args:
        company_name: Full company name.
        line_item_name: Full line-item label.

    Returns:
        Sorted list of fiscal-year integers.
    """
    return list_available_years(company_name, line_item_name)


@_make_tool
def calculate_difference_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the *absolute* change ``new_value − old_value``.

    Args:
        new_value: More recent numerical value.
        old_value: Earlier numerical value.

    Returns:
        Difference between the two inputs as ``float``.
    """
    return calculate_difference(new_value, old_value)


@_make_tool
def calculate_percentage_change_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the **percentage** change from ``old_value`` to ``new_value``.

    Args:
        new_value: More recent numerical value.
        old_value: Earlier numerical value.

    Returns:
        Percent change expressed as a float (e.g. ``-11.7``).
    """
    return calculate_percentage_change(new_value, old_value)

################################################################################
# Distractor / nice-to-have wrapper                                           #
################################################################################


@_make_tool
def get_top_n_line_items_tool(company_name: str, fiscal_year: int, n: int = 3) -> List[Tuple[str, float]]:
    """Return the ``n`` largest line-items for a company in a given year.

    Args:
        company_name: Full company name.
        fiscal_year: Four-digit fiscal year.
        n: Number of top line items to return (default ``3``).

    Returns:
        List of ``(line_item_name, amount_thousands)`` tuples sorted by amount
        in descending order.
    """
    return get_top_n_line_items(company_name, fiscal_year, n)


###############################################################################
# Public export – THIS is what agent_runner.py expects                        #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_line_item_id_tool,
    fetch_amount_tool,
    list_available_years_tool,
    calculate_difference_tool,
    calculate_percentage_change_tool,
    get_top_n_line_items_tool,  # Keep distractor for parity with agent.py
]
