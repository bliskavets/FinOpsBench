from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Adaptor that exposes the helper functions in ``tools_augmented.py`` to the
*smolagents* framework.  Each helper is wrapped with the ``@_make_tool``
decorator so that *smolagents* can derive a JSON schema for tool-calling from
its docstring and type hints.  All wrapped tool objects are gathered in the
public ``TOOLS`` list which is imported by ``agent_runner.py``.
"""

from typing import List, Tuple

import tools_augmented as _t
from smolagents.tools import tool as _make_tool

###############################################################################
# Snapshot-level tools
###############################################################################


@_make_tool
def get_snapshot_balance_tool(liability_type: str, snapshot_date: str) -> int:  # noqa: D401
    """Return the point-in-time balance (millions USD) for *liability_type*.

    Args:
        liability_type: Liability category such as ``"exit_cost"`` or
            ``"pension"``.
        snapshot_date: ISO date string (``YYYY-MM-DD``), e.g. ``"2014-12-31"``.

    Returns:
        Balance in millions of U.S. dollars recorded for the specified
        *liability_type* on *snapshot_date*.
    """
    return _t.get_snapshot_balance(liability_type, snapshot_date)


@_make_tool
def get_year_end_balance_tool(liability_type: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the 31-Dec balance for *liability_type* in *fiscal_year*.

    Args:
        liability_type: Liability category name.
        fiscal_year: Four-digit fiscal year, e.g. ``2014``.

    Returns:
        Balance at fiscal year-end, in millions USD.
    """
    return _t.get_year_end_balance(liability_type, fiscal_year)


@_make_tool
def list_snapshots_for_year_tool(liability_type: str, fiscal_year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """List all (date, balance) snapshots recorded within *fiscal_year*.

    Args:
        liability_type: Liability category.
        fiscal_year: Fiscal year of interest.

    Returns:
        List of tuples ``[(snapshot_date, balance), …]`` where *balance* is in
        millions USD.
    """
    return _t.list_snapshots_for_year(liability_type, fiscal_year)

###############################################################################
# Movement-level tools
###############################################################################


@_make_tool
def get_total_movements_tool(liability_type: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the signed sum of all movements for the year.

    Args:
        liability_type: Liability category name.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Net movement amount (millions USD – positive increases the liability,
        negative decreases it).
    """
    return _t.get_total_movements(liability_type, fiscal_year)


@_make_tool
def get_movement_breakdown_tool(liability_type: str, fiscal_year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Detailed movement breakdown for *liability_type* in *fiscal_year*.

    Args:
        liability_type: Liability type string.
        fiscal_year: Fiscal year, e.g. ``2014``.

    Returns:
        List of ``(movement_type, amount)`` tuples where *amount* is in
        millions USD.
    """
    return _t.get_movement_breakdown(liability_type, fiscal_year)

###############################################################################
# Generic math helpers
###############################################################################


@_make_tool
def compute_absolute_difference_tool(a: int, b: int) -> int:  # noqa: D401
    """Return the absolute difference ``|a – b|``.

    Args:
        a: First integer value.
        b: Second integer value.

    Returns:
        The non-negative absolute difference between *a* and *b*.
    """
    return _t.compute_absolute_difference(a, b)


@_make_tool
def compute_absolute_value_tool(x: int) -> int:  # noqa: D401
    """Return the absolute value of *x*.

    Args:
        x: Integer value whose absolute value should be returned.

    Returns:
        ``abs(x)`` – a non-negative integer.
    """
    return _t.compute_absolute_value(x)


@_make_tool
def add_numbers_tool(*values: int) -> int:  # noqa: D401
    """Return the arithmetic sum of all supplied integers.

    Args:
        values: One or more integers to be added together.  Because the
            function signature uses the ``*values`` var-positional notation,
            callers can supply any number of separate integers (e.g.,
            ``1, 2, 3``) or unpack an existing sequence with ``*``.

    Returns:
        Integer sum of *values*.
    """
    return _t.add_numbers(*values)

###############################################################################
# Meta / distractor helper
###############################################################################


@_make_tool
def list_liability_types_tool() -> List[str]:  # noqa: D401
    """Return all distinct liability types present in the database.

    Returns:
        A list of liability-type strings such as ``["exit_cost", "pension"]``.
    """
    return _t.list_liability_types()

###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    # Snapshot helpers
    get_snapshot_balance_tool,
    get_year_end_balance_tool,
    list_snapshots_for_year_tool,

    # Movement helpers
    get_total_movements_tool,
    get_movement_breakdown_tool,

    # Math helpers
    compute_absolute_difference_tool,
    compute_absolute_value_tool,
    add_numbers_tool,

    # Meta / distractor
    list_liability_types_tool,
]
