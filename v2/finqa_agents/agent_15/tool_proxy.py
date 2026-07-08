from __future__ import annotations

"""tool_proxy.py – exposes finance-specific helper functions to *smolagents*

This file simply wraps the low-level functions in *tools_augmented.py* with the
`@tool` decorator supplied by the *smolagents* library so that
`agent_runner.py` can import a ready-to-use ``TOOLS`` list.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_types,
    list_reorganization_components,
    get_component_amount_millions,
    get_reorganization_total_millions,
    get_interest_expense_total_millions,  # ← intentional distractor
)

###############################################################################
# Wrapper functions – these are the ACTUAL tools visible to the LLM agent     #
###############################################################################


@_make_tool
def list_statement_types_tool(year: int) -> List[str]:  # noqa: D401
    """Return every statement type that exists for the specified *year*.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A list of statement-type strings such as
        ``["reorganization_items", "interest_expense"]``.
    """

    return list_statement_types(year)


@_make_tool
def list_reorganization_components_tool(year: int) -> List[str]:  # noqa: D401
    """List the component descriptions within the *reorganization_items* statement.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A list of component names appearing in the airline’s
        *reorganization_items* statement for the given year.
    """

    return list_reorganization_components(year)


@_make_tool
def get_component_amount_millions_tool(
    year: int,
    statement_type: str,
    component_keyword: str,
) -> Optional[float]:  # noqa: D401
    """Fetch the amount (in millions of USD) booked for a component.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).
        statement_type: Statement category, e.g. ``"reorganization_items"``.
        component_keyword: Case-insensitive substring that identifies the
            desired component (e.g. ``"labor-related deemed"``).

    Returns:
        The numeric amount recorded for the component (*millions*), or
        ``None`` if not found.
    """

    return get_component_amount_millions(year, statement_type, component_keyword)


@_make_tool
def get_reorganization_total_millions_tool(year: int) -> Optional[float]:  # noqa: D401
    """Return the total (in millions) of the *reorganization_items* statement.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        Float representing the statement total in millions of USD, or ``None``
        if the statement is absent.
    """

    return get_reorganization_total_millions(year)


@_make_tool
def get_interest_expense_total_millions_tool(year: int) -> Optional[float]:  # noqa: D401
    """(Decoy) Return the total (in millions) of the *interest_expense* statement.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Float for the interest-expense total (millions), or ``None`` if the
        statement does not exist for the given year.  This tool is **not
        required** to solve the benchmark task – it merely adds noise.
    """

    return get_interest_expense_total_millions(year)


# ---------------------------------------------------------------------------
# Aggregate the tool objects in a list that agent_runner.py imports.
# ---------------------------------------------------------------------------
TOOLS = [
    list_statement_types_tool,
    list_reorganization_components_tool,
    get_component_amount_millions_tool,
    get_reorganization_total_millions_tool,
    get_interest_expense_total_millions_tool,  # distractor included deliberately
]
