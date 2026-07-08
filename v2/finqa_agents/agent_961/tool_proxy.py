from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the augmented-finance environment’s helper
functions as *smolagents* tools.  The public symbol required by
``agent_runner.py`` is the list ``TOOLS`` that contains every decorated
function object.

All doc-strings follow the style expected by *smolagents* so that JSON
schemas can be generated automatically (each argument has an explicit
explanatory line).
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific business logic imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_cash_flow_item_names,
    get_cash_flow_amount,
    calculate_percentage_change,
    format_percentage,
    get_random_cash_flow_amount,  # ← intentional distractor
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* cash-flow data exists.

    Args:
        None
    Returns:
        A list of fiscal years sorted in ascending order.
    """

    return list_available_years()


@_make_tool
def list_cash_flow_item_names_tool() -> List[str]:
    """Return the catalogue of cash-flow line-item names present in the DB.

    Args:
        None
    Returns:
        A list of exact line-item names as stored in the database.
    """

    return list_cash_flow_item_names()


@_make_tool
def get_cash_flow_amount_tool(year: int, item_name: str) -> int:
    """Fetch a specific cash-flow amount (in millions USD).

    Args:
        year: Fiscal year for which the amount is requested (e.g. ``2011``).
        item_name: Exact cash-flow line-item name (e.g. "net cash provided by operating activities").
    Returns:
        The numeric amount in *millions* of USD corresponding to *item_name* in *year*.
    """

    return get_cash_flow_amount(year, item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float, decimals: int = 2) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Comparative value.
        decimals: Number of decimal places to round the result to (default ``2``).
    Returns:
        Percentage change rounded to the requested precision.
    """

    return calculate_percentage_change(old_value, new_value, decimals)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format *value* as a signed percentage string with a trailing "%".

    Args:
        value: Numeric percentage (e.g. ``-10`` or ``5.75``).
    Returns:
        A human-readable string such as "-10%" or "+5.75%".
    """

    return format_percentage(value)


# ---------------------------------------------------------------------------
# Distractor tool – not required for the optimal reasoning path but keeps the
# interface identical to the one used during agent training.
# ---------------------------------------------------------------------------


@_make_tool
def get_random_cash_flow_amount_tool(year: int) -> int:
    """Return a *random* cash-flow amount for the specified fiscal year.

    Note: this is a distractor tool and is **not** necessary for the correct
    reasoning chain.

    Args:
        year: Fiscal year to sample from.
    Returns:
        A randomly selected cash-flow figure (millions USD) for that year.
    """

    return get_random_cash_flow_amount(year)


###############################################################################
#                                 Exports                                    #
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_cash_flow_item_names_tool,
    get_cash_flow_amount_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_random_cash_flow_amount_tool,  # distractor
]
