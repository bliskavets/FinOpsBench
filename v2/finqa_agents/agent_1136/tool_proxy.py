from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` containing *smolagents*-compatible tool
wrappers around the domain-logic functions defined in
``tools_augmented.py``.  Each wrapper is decorated with
``@smolagents.tools.tool`` and has a Google-style docstring that lists **all
arguments and the return value**, as required by *smolagents*' JSON-schema
extractor.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real business-logic functions under private aliases so that the
# public wrapper names remain clean and clash-free.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cta_components_for_year as _list_cta_components_for_year,
    get_quarterly_amounts as _get_quarterly_amounts,
    get_yearly_component_total as _get_yearly_component_total,
    absolute_value as _absolute_value,
    compare_absolute as _compare_absolute,
    bool_to_yes_no as _bool_to_yes_no,
    total_stock_cash_spent as _total_stock_cash_spent,
)

# ---------------------------------------------------------------------------
# Wrapper functions registered as *smolagents* tools – each has a fully
# specified Google-style docstring so that *smolagents* can derive the JSON
# schema without errors.
# ---------------------------------------------------------------------------


@_make_tool
def list_cta_components_for_year(year: int) -> List[str]:
    """Return the distinct CTA *component codes* that exist for *year*.

    Args:
        year: Fiscal year expressed as four digits (e.g. ``2011``).

    Returns:
        A list of strings such as ``["translation_adj", "tax_effect", ...]``.
    """

    return _list_cta_components_for_year(year)


@_make_tool
def get_quarterly_amounts(year: int, component_code: str) -> List[int]:
    """Return the list of quarterly amounts for one CTA component.

    Args:
        year:           Four-digit fiscal year (e.g. ``2011``).
        component_code: Code identifying the CTA component, for example
            ``"translation_adj"`` or ``"tax_effect"``.

    Returns:
        A list containing up to four signed integers (Q1 → Q4) expressed in
        *thousands* of currency units.  Missing quarters are omitted.
    """

    return _get_quarterly_amounts(year, component_code)


@_make_tool
def get_yearly_component_total(year: int, component_code: str) -> int:
    """Return the aggregated yearly total for a CTA component.

    Args:
        year:           Four-digit fiscal year.
        component_code: CTA component code whose total is requested.

    Returns:
        Signed integer representing the sum of all four quarters (in
        thousands).  A ``ValueError`` is propagated if the component does not
        exist for the specified year.
    """

    return _get_yearly_component_total(year, component_code)


@_make_tool
def absolute_value(number: int) -> int:
    """Return ``abs(number)``.

    Args:
        number: Integer whose absolute value is required.

    Returns:
        Non-negative integer equal to ``|number|``.
    """

    return _absolute_value(number)


@_make_tool
def compare_absolute(first: int, second: int) -> bool:
    """Compare the absolute magnitudes of *first* and *second*.

    Args:
        first:  First integer operand.
        second: Second integer operand.

    Returns:
        ``True`` if ``|first|`` is **strictly greater** than ``|second|``;
        otherwise ``False``.
    """

    return _compare_absolute(first, second)


@_make_tool
def bool_to_yes_no(flag: bool) -> str:
    """Convert a boolean value to the literal ``"yes"`` or ``"no"``.

    Args:
        flag: Boolean value to convert.

    Returns:
        ``"yes"`` when *flag* is ``True``; otherwise ``"no"``.
    """

    return _bool_to_yes_no(flag)


# ---------------------------------------------------------------------------
# Extra / distraction tool – not needed for the optimal reasoning path.
# ---------------------------------------------------------------------------


@_make_tool
def total_stock_cash_spent(year: int) -> int:
    """Return cash spent on share repurchases for *year* (noise tool).

    Args:
        year: Fiscal year.

    Returns:
        Total cash spent (in thousands of currency units) on stock
        repurchases during the specified fiscal year.
    """

    return _total_stock_cash_spent(year)


# ---------------------------------------------------------------------------
# Collection imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_cta_components_for_year,
    get_quarterly_amounts,
    get_yearly_component_total,
    absolute_value,
    compare_absolute,
    bool_to_yes_no,
    total_stock_cash_spent,
]
