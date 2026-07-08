from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *exact* set of tools that the LLM agent is allowed to
invoke when solving the statutory-capital question.  Each public wrapper below
is decorated with `@_make_tool` (the alias for `smolagents.tools.tool`).  The
wrappers do nothing other than forward the call to the underlying domain
function implemented in *tools_augmented.py* – but they add rich, structured
DocStrings so that **smolagents** can auto-generate JSON-schemas for the
functions.

At the bottom of the file, the six wrappers are collected into the list
`TOOLS`; `agent_runner.py` imports and uses this list when instantiating the
`ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-layer functions (the real business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_adjustment_types,
    search_adjustment_types,
    get_adjustment_amount,
    compute_percent_change,
    get_subsidiary_capital_surplus,
    compute_difference,
)

###############################################################################
# Thin, schema-annotated wrappers
###############################################################################


@_make_tool
def list_all_adjustment_types_tool() -> List[str]:
    """Return **all** adjustment-type names stored in the synthetic database.

    The helper gives a quick overview of the universe of statutory & accounting
    adjustments that exist in the data set.  It takes no arguments.

    Returns:
        A list of adjustment-type names ordered alphabetically.
    """

    return list_all_adjustment_types()


@_make_tool
def search_adjustment_types_tool(keyword: str) -> List[str]:
    """Find adjustment-type names containing the supplied *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside adjustment-type names.  Example:
                  "a&e".

    Returns:
        A list (possibly empty) with every matching adjustment-type name.
    """

    return search_adjustment_types(keyword)


@_make_tool
def get_adjustment_amount_tool(year: int, adjustment_type_name: str) -> float:
    """Fetch the amount (in millions of USD) recorded for an adjustment.

    Args:
        year: Calendar year of interest – e.g. **2009**.
        adjustment_type_name: *Exact* adjustment-type name as stored in the DB
                              – e.g. "A&E liabilities discount".

    Returns:
        The numeric amount (float; millions of USD) for the specified
        `(year, adjustment_type_name)` pair.
    """

    return get_adjustment_amount(year, adjustment_type_name)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute the percent change from *old_value* → *new_value*.

    Args:
        old_value: Baseline (denominator) value.
        new_value: Comparative value.
        precision: Number of decimal places to display in the formatted result.
                    Defaults to **1**.

    Returns:
        A human-readable percent string such as "1.9%".
    """

    return compute_percent_change(old_value, new_value, precision)


@_make_tool
def get_subsidiary_capital_surplus_tool(region_name: str, year: int) -> float:
    """Return statutory capital & surplus for a subsidiary *region* in a *year*.

    Args:
        region_name: Name of the subsidiary region (e.g., "Bermuda").
        year: Calendar year – e.g. **2008**.

    Returns:
        Capital & surplus expressed in millions of USD.
    """

    return get_subsidiary_capital_surplus(region_name, year)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Return the arithmetic difference `value_b – value_a`.

    Args:
        value_a: First numeric operand.
        value_b: Second numeric operand.

    Returns:
        `value_b` minus `value_a` (float).
    """

    return compute_difference(value_a, value_b)


# ---------------------------------------------------------------------------
# Public aggregate – this is what *agent_runner.py* imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_adjustment_types_tool,
    search_adjustment_types_tool,
    get_adjustment_amount_tool,
    compute_percent_change_tool,
    get_subsidiary_capital_surplus_tool,
    compute_difference_tool,
]
