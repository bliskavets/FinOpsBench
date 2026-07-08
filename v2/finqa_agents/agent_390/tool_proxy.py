from __future__ import annotations

"""tool_proxy.py
-----------------
Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools
so that they can be invoked by the LLM agent orchestrated in
``agent_runner.py``.

Every helper is wrapped with ``@tool`` from *smolagents*.  The wrapped
callables are collected in the public ``TOOLS`` list that
``agent_runner.py`` expects to import.
"""

from typing import List

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_transaction_types,
    get_transaction_type_id,
    get_year_id,
    get_transaction_units_by_id,
    calculate_percentage,
    get_total_compensation_expense,
    get_fair_value_of_grants,
)

# ---------------------------------------------------------------------------
# smolagents decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required for the optimal reasoning chain                       #
###############################################################################


@_make_tool
def list_available_transaction_types_tool() -> List[str]:
    """Return a sorted list of all recognised transaction-type names.

    Examples include ``'granted'``, ``'cancelled'``, ``'vested'``, etc.

    Args:
    Returns:
        A list of human-readable transaction-type names sorted alphabetically.
    """

    return list_available_transaction_types()


@_make_tool
def get_transaction_type_id_tool(name: str) -> int:
    """Translate a human-readable transaction-type *name* into its database ID.

    Args:
        name: Transaction-type label such as ``'cancelled'``.
    Returns:
        Primary-key integer corresponding to *name* in ``transaction_types``.
    """

    return get_transaction_type_id(name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal identifier for a given calendar year.

    Args:
        year: Four-digit year (e.g. ``2013``).
    Returns:
        Integer primary key from the ``years`` table that corresponds to *year*.
    """

    return get_year_id(year)


@_make_tool
def get_transaction_units_by_id_tool(year: int, transaction_type_id: int) -> int:
    """Fetch the *units* figure for the specified (year, transaction-type) pair.

    Args:
        year: Calendar year (e.g. ``2013``).
        transaction_type_id: ID obtained from :pyfunc:`get_transaction_type_id_tool`.
    Returns:
        Number of units pertaining to the supplied parameters.
    """

    return get_transaction_units_by_id(year, transaction_type_id)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, precision: int = 2) -> str:
    """Compute ``part / whole`` expressed as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator.
        precision: Decimal places for the output (default: ``2``).
    Returns:
        Percentage formatted with *precision* decimal places followed by ``'%'``.
    """

    return calculate_percentage(part, whole, precision)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def get_total_compensation_expense_tool(year: int) -> int:
    """Return the (synthetic) total compensation expense for the given *year*.

    Args:
        year: Fiscal year (e.g. ``2013``) for which to retrieve the amount.
    Returns:
        Total compensation expense expressed in the synthetic integer units
        stored in the database.
    """

    return get_total_compensation_expense(year)


@_make_tool
def get_fair_value_of_grants_tool(year: int) -> int:
    """Return the (synthetic) aggregate fair-value of grants for the given *year*.

    Args:
        year: Fiscal year (e.g. ``2012``).
    Returns:
        Synthetic fair-value figure (integer units).  This is a decoy tool and
        is not required for the main task.
    """

    return get_fair_value_of_grants(year)

###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    # Core
    list_available_transaction_types_tool,
    get_transaction_type_id_tool,
    get_year_id_tool,
    get_transaction_units_by_id_tool,
    calculate_percentage_tool,
    # Distractions
    get_total_compensation_expense_tool,
    get_fair_value_of_grants_tool,
]
