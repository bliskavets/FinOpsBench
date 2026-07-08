from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions contained in *tools_augmented.py*
via the `@_make_tool` decorator from HuggingFace’s *smolagents* so that they
can be consumed by `agent_runner.py` (or any other *smolagents* ToolCalling
agent).

Every wrapper below is a very thin shim: it forwards directly to the real
implementation in *tools_augmented.py* while providing a properly formatted
Google-style docstring so that *smolagents* can auto-generate a JSON schema
for the tool.
"""

from typing import List, Tuple, Dict

from tools_augmented import (
    list_fiscal_years,
    get_year_id,
    list_reserve_types,
    get_reserve_type_id,
    get_reserve_amount_components,
    sum_amounts,
    # --- Distractor helpers (not needed for the optimal plan) -------------
    get_letters_of_credit_total,
    get_all_reserve_components_for_year,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                               Core tools                                    #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year contained inside the finance database.

    Args:
    Returns:
        A list of calendar years in ascending order (e.g. ``[2006, 2007, …]``).
    """

    return list_fiscal_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a *calendar* year into its internal surrogate key.

    Args:
        year: Fiscal year expressed as a four-digit integer (e.g. ``2008``).
    Returns:
        The primary-key value from the ``fiscal_years`` table corresponding to
        *year*.
    """

    return get_year_id(year)


@_make_tool
def list_reserve_types_tool() -> List[str]:
    """List every reserve-type category stored in the database.

    Args:
    Returns:
        Alphabetically sorted list of textual reserve-type names.
    """

    return list_reserve_types()


@_make_tool
def get_reserve_type_id_tool(type_name: str) -> int:
    """Convert a textual reserve-type name into its internal identifier.

    Args:
        type_name: Exact reserve-type string (e.g. ``"unfunded_commitments"``).
    Returns:
        Surrogate key from the ``reserve_types`` table.
    """

    return get_reserve_type_id(type_name)


@_make_tool
def get_reserve_amount_components_tool(
    year_id: int,
    reserve_type_id: int,
) -> List[Tuple[str, int]]:
    """Fetch component-level reserve amounts for a (year, reserve_type) pair.

    Args:
        year_id: Surrogate year key obtained via :pyfunc:`get_year_id_tool`.
        reserve_type_id: Surrogate reserve-type key obtained via
            :pyfunc:`get_reserve_type_id_tool`.
    Returns:
        A list of tuples ``(component_name, amount_millions)``.
    """

    return get_reserve_amount_components(year_id, reserve_type_id)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer amounts.

    Args:
        amounts: Sequence of values already expressed in *millions* of USD.
    Returns:
        The summed value as an integer.
    """

    return sum_amounts(amounts)

###############################################################################
#                           Distractor / noise tools                          #
###############################################################################


@_make_tool
def get_letters_of_credit_total_tool(year: int) -> int:
    """Return the reserve set aside for letters of credit in *year*.

    This helper is **not** required for the optimal solution but is exposed to
    increase the agent's search space.

    Args:
        year: Calendar year (e.g. ``2008``).
    Returns:
        Reserve amount in millions of USD.
    """

    return get_letters_of_credit_total(year)


@_make_tool
def get_all_reserve_components_for_year_tool(
    year: int,
) -> Dict[str, List[Tuple[str, int]]]:
    """Return every reserve component for every reserve type in *year*.

    Args:
        year: Calendar year of interest.
    Returns:
        Mapping ``reserve_type -> [(component_name, amount_millions), …]``.
    """

    return get_all_reserve_components_for_year(year)

###############################################################################
#                           Tool registry                                    #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    get_year_id_tool,
    list_reserve_types_tool,
    get_reserve_type_id_tool,
    get_reserve_amount_components_tool,
    sum_amounts_tool,
    # Distractors
    get_letters_of_credit_total_tool,
    get_all_reserve_components_for_year_tool,
]
