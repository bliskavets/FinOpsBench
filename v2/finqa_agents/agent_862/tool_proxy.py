from __future__ import annotations
"""tool_proxy.py
Expose the same finance-domain helper functions that live in
`tools_augmented.py`, but wrap each one with the `@tool` decorator from
*smolagents* so that they can be called by a `ToolCallingAgent`.

The *only* public symbol needed by `agent_runner.py` is the list called
`TOOLS`, which must contain the decorated callables.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying (undecorated) back-end functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_type_names,
    get_share_type_id_by_name,
    get_year_end_nonvested_shares_by_id,
    get_in_year_nonvested_share_movements_by_id,
    get_total_option_intrinsic_value,
    get_cash_received_from_option_exercises,
)

# ---------------------------------------------------------------------------
# Wrap each back-end function with @tool so smolagents can auto-generate the
# JSON schema that the OpenAI Tool Calling API requires.  IMPORTANT: every
# argument must be documented in the docstring; otherwise smolagents raises
# a DocstringParsingException.
# ---------------------------------------------------------------------------


@_make_tool
def list_share_type_names_tool() -> List[str]:
    """Return all *share-type* names present in the synthetic-finance database.

    Args:
        None
    Returns:
        A list of share-type names sorted in ascending order.
    """

    return list_share_type_names()


@_make_tool
def get_share_type_id_by_name_tool(name: str) -> int:
    """Return the internal numeric identifier for a given share-type *name*.

    Args:
        name: Share-type name, e.g. ``"incentive_performance_unit"``.
    Returns:
        The integer primary-key ID corresponding to the supplied share type.
    """

    return get_share_type_id_by_name(name)


@_make_tool
def get_year_end_nonvested_shares_by_id_tool(share_type_id: int, fiscal_year: int) -> int:
    """Return the year-end balance (in thousands) of *non-vested* shares.

    Args:
        share_type_id: Numeric ID that identifies the share type (see
            :pyfunc:`get_share_type_id_by_name_tool`).
        fiscal_year: Fiscal year whose year-end balance you wish to fetch,
            e.g. ``2013``.
    Returns:
        The number of non-vested shares outstanding *at year-end* expressed
        in thousands.
    """

    return get_year_end_nonvested_shares_by_id(share_type_id, fiscal_year)


@_make_tool
def get_in_year_nonvested_share_movements_by_id_tool(
    share_type_id: int, fiscal_year: int
) -> List[Tuple[str, int]]:
    """Return all in-year movements (grants, vestings, forfeitures …).

    Args:
        share_type_id: Numeric ID of the share type of interest.
        fiscal_year:   Year whose movements you wish to inspect, e.g. ``2013``.
    Returns:
        A list of tuples ``(movement_type, amount_thousands)`` in the order
        they were recorded in the database.
    """

    return get_in_year_nonvested_share_movements_by_id(share_type_id, fiscal_year)


# ----------------------------- Noise / distraction tools --------------------

@_make_tool
def get_total_option_intrinsic_value_tool(year: int) -> int:
    """Return total *intrinsic value* (USD millions) of options exercised.

    Args:
        year: Fiscal year of interest, e.g. ``2012``.
    Returns:
        Intrinsic value (in USD millions) of options exercised in the given
        year.
    """

    return get_total_option_intrinsic_value(year)


@_make_tool
def get_cash_received_from_option_exercises_tool(year: int) -> int:
    """Return the *cash received* (USD millions) from option exercises.

    Args:
        year: Fiscal year of interest, e.g. ``2011``.
    Returns:
        Cash received (in USD millions) from option exercises in the specified
        year.
    """

    return get_cash_received_from_option_exercises(year)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_share_type_names_tool,
    get_share_type_id_by_name_tool,
    get_year_end_nonvested_shares_by_id_tool,
    get_in_year_nonvested_share_movements_by_id_tool,
    # Noise / distraction tools
    get_total_option_intrinsic_value_tool,
    get_cash_received_from_option_exercises_tool,
]
