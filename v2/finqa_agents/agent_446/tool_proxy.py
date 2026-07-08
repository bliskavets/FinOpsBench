from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented helper functions as *smolagents* tools.

smolagents automatically turns a Python function into a JSON-schema based
callable by analysing the function signature *and* its docstring.  Each
parameter that appears in the signature **must also be documented** inside
an ``Args:`` section; otherwise the library raises a
``DocstringParsingException``.  The initial version of this proxy file did
not meet that requirement.  This revision adds fully-fledged docstrings for
all wrapper functions so that smolagents can successfully derive the schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_beginning_balance,
    get_explicit_ending_balance,
    list_components,
    get_component_amount,
    get_component_sign,
    compute_ending_balance_from_components,
    get_total_positive_adjustments,
    get_total_negative_adjustments,
    compute_percentage_change,
)

###############################################################################
# Wrapper functions – each one mirrors a helper in *tools_augmented.py*       #
###############################################################################


@_make_tool
def get_beginning_balance_tool(year: int) -> int:
    """Return the *beginning* balance of unrecognised tax benefits for a year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        Beginning balance expressed in **thousands of U.S. dollars**.
    """

    return get_beginning_balance(year)


@_make_tool
def get_explicit_ending_balance_tool(year: int) -> int:
    """Return the ending balance that is *explicitly stored* for the year.

    Args:
        year: Fiscal year whose ending balance is requested.

    Returns:
        Ending balance (thousands of USD) exactly as recorded in the DB.
    """

    return get_explicit_ending_balance(year)


@_make_tool
def list_components_tool(year: int) -> List[str]:
    """List all adjustment component names recorded for a fiscal year.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of component names (*case preserved*).
    """

    return list_components(year)


@_make_tool
def get_component_amount_tool(year: int, component_name: str) -> int:
    """Return the *absolute* magnitude of a component for the given year.

    Args:
        year:           Fiscal year.
        component_name: Name of the adjustment component (case-insensitive).

    Returns:
        Amount in thousands of USD (always a positive integer).
    """

    return get_component_amount(year, component_name)


@_make_tool
def get_component_sign_tool(component_name: str) -> int:
    """Return the arithmetic sign associated with a component.

    Args:
        component_name: Adjustment component whose sign is needed.

    Returns:
        ``+1`` for increases, ``-1`` for decreases, ``0`` for neutral items.
    """

    return get_component_sign(component_name)


@_make_tool
def compute_ending_balance_from_components_tool(year: int, *, exclude_decoys: bool = False) -> int:
    """Reconstruct the ending balance by applying all signed components.

    Args:
        year:            Fiscal year.
        exclude_decoys:  If ``True`` ignore components whose sign is ``NULL``.

    Returns:
        Ending balance (thousands of USD) derived from components.
    """

    return compute_ending_balance_from_components(year, exclude_decoys)


@_make_tool
def get_total_positive_adjustments_tool(year: int) -> int:
    """Return the sum of *positive-effect* components for the year.

    Args:
        year: Fiscal year.

    Returns:
        Total positive adjustments (thousands of USD).
    """

    return get_total_positive_adjustments(year)


@_make_tool
def get_total_negative_adjustments_tool(year: int) -> int:
    """Return the sum – as a *positive magnitude* – of negative components.

    Args:
        year: Fiscal year.

    Returns:
        Total magnitude of negative adjustments (thousands of USD).
    """

    return get_total_negative_adjustments(year)


@_make_tool
def compute_percentage_change_tool(original_amount: int, new_amount: int, decimals: int = 1) -> str:
    """Compute a percentage change and format the result.

    Args:
        original_amount: Baseline amount (thousands USD).
        new_amount:      Comparison amount (thousands USD).
        decimals:        Number of decimal places in the output (default 1).

    Returns:
        Percentage change string, e.g. ``"4.3%"``.
    """

    return compute_percentage_change(original_amount, new_amount, decimals)

###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    get_beginning_balance_tool,
    get_explicit_ending_balance_tool,
    list_components_tool,
    get_component_amount_tool,
    get_component_sign_tool,
    compute_ending_balance_from_components_tool,
    get_total_positive_adjustments_tool,
    get_total_negative_adjustments_tool,
    compute_percentage_change_tool,
]
