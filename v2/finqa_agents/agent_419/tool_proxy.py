from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around the public helper
functions defined in tools_augmented.py.

Each wrapper is decorated with `smolagents.tools.tool`, which inspects the
function’s *docstring* to build a JSON schema for function-calling LLMs.  The
schema generator is strict: every parameter mentioned in the signature **must
appear** in an ``Args:`` section of the docstring with a human-readable
explanation.  Likewise, a ``Returns:`` section is expected when the function
produces a value.  Failing to satisfy those requirements raises a
``DocstringParsingException`` at import time (exactly what happened in the
traceback you saw).

The corrected version below provides fully-specified Google-style docstrings
for every tool, thereby allowing *smolagents* to derive the JSON schema
without errors.  The business logic is unchanged – we simply forward the call
to the underlying implementation in ``tools_augmented.py``.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_base_capex,
    get_capex_adjustments,
    sum_numbers,
    average,
    compute_net_capex,
    list_quarterly_capex,
)

###############################################################################
# Wrapper functions – each turned into a callable *tool* for the agent        #
###############################################################################

@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of all business segments present in the database.

    Args:
        None
    Returns:
        A list with one string per business segment (e.g. ``["Corporate", …]``).
    """
    return list_segments()


@_make_tool
def get_base_capex_tool(segment: str, year: int) -> float:
    """Return the *base* capital-expenditure amount (in millions of USD).

    Args:
        segment: Business-segment name (case-insensitive, e.g. ``"Corporate"``).
        year:    Fiscal year (e.g. ``2015``).
    Returns:
        The base capital-expenditure figure, expressed in millions of dollars.
    """
    return get_base_capex(segment, year)


@_make_tool
def get_capex_adjustments_tool(
    segment: str,
    year: int,
    adj_type: Optional[str] = None,
) -> List[float]:
    """Return adjustment amounts (positive *or* negative) for a segment/year.

    Args:
        segment:  Business-segment name (e.g. ``"Corporate"``).
        year:     Fiscal year of interest (e.g. ``2015``).
        adj_type: Optional filter for a specific adjustment category such as
                   ``"Reimbursement"``.  When *None*, **all** adjustment types
                   are returned.
    Returns:
        A list of numeric adjustment amounts (in millions).  The list may be
        empty when no adjustments exist for the given criteria.
    """
    return get_capex_adjustments(segment, year, adj_type)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic **sum** of the supplied numbers.

    Args:
        numbers: A list of floating-point values to be added together.
    Returns:
        The total obtained by summing every element in *numbers*.
    """
    return sum_numbers(numbers)


@_make_tool
def average_tool(numbers: List[float]) -> float:
    """Return the arithmetic **mean** of the supplied numbers.

    Args:
        numbers: A **non-empty** list of floating-point values.
    Returns:
        The average (mean) of the values in *numbers*.
    """
    return average(numbers)


@_make_tool
def compute_net_capex_tool(segment: str, year: int) -> float:
    """Return *base + adjustments* capital expenditure for the given year.

    Args:
        segment: Business-segment name (case-insensitive).
        year:    Fiscal year (e.g. ``2015``).
    Returns:
        The net capital-expenditure amount (in millions of USD) after adding
        all relevant adjustments to the base figure.
    """
    return compute_net_capex(segment, year)


@_make_tool
def list_quarterly_capex_tool(segment: str, year: int) -> List[Tuple[int, float]]:
    """Return quarterly capital-expenditure amounts for informational use.

    Args:
        segment: Business-segment name.
        year:    Fiscal year.
    Returns:
        A list of ``(quarter, amount)`` tuples, where *amount* is expressed in
        millions of USD.  This tool is **not** required for the optimal
        solution and serves mainly as a distractor.
    """
    return list_quarterly_capex(segment, year)

###############################################################################
# Public registry consumed by agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_segments_tool,
    get_base_capex_tool,
    get_capex_adjustments_tool,
    sum_numbers_tool,
    average_tool,
    compute_net_capex_tool,
    list_quarterly_capex_tool,  # non-essential / distractor
]
