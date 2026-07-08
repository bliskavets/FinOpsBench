from __future__ import annotations

"""
Proxy layer that re-exports the helpers defined in ``tools_augmented.py`` as
HuggingFace **smolagents** *Tool* objects.

NOTE ON SCHEMA ISSUE
--------------------
OpenAI’s *function-calling* interface (used internally by *smolagents*) is
rather strict about JSON-Schema validity.  In particular, every **array**
parameter must specify the schema of its *items*.  When the parameter is
annotated as ``List[Tuple[str, float]]`` the automatic schema generation in
*smolagents* omits the required ``items`` section and the OpenAI API rejects
it with
    "Invalid schema … array schema missing items".

To sidestep this, ``sum_amounts_tool`` now declares its argument simply as
``components: list[dict]`` – an array of *objects* – for which a fully valid
schema *is* produced.  The runtime helper is tolerant and will happily accept
any of the following shapes produced by the LLM:
    • {"category": "Medical", "amount": 1234.0}
    • {"0": "Medical", "1": 1234.0}
    • ["Medical", 1234.0]
Any element that looks like a sequence (``list`` / ``tuple``) is interpreted
as ``(category_name, amount_thousands)`` whereas a ``dict`` is expected to
contain an ``amount``‐like numeric value (see implementation for details).
"""

from typing import List, Tuple, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_expense_categories,
    get_personal_injury_expense_components,
    get_personal_injury_liability_components,
    sum_amounts as _sum_amounts_impl,
    thousands_to_millions,
    get_depreciation_expense,
    get_environmental_reserve,
    compute_ratio,
)

###############################################################################
#  Thin wrappers (with fully-specified docstrings)                            #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return *all* personal-injury expense category names.

    Args:
        None
    Returns:
        list[str]: Category names found in the internal database (e.g.
            ``["Medical", "Legal", "Rehabilitation"]``).
    """

    return list_expense_categories()


@_make_tool
def get_personal_injury_expense_components_tool(year: int) -> List[Tuple[str, float]]:  # noqa: E501
    """Return every personal-injury *expense* component for ``year``.

    Args:
        year (int): Fiscal year of interest (e.g. ``2006``).

    Returns:
        list[tuple[str, float]]: ``(category_name, amount_thousands)`` pairs
        where the monetary amount is stored in **thousands** of USD.
    """

    return get_personal_injury_expense_components(year)


@_make_tool
def get_personal_injury_liability_components_tool(year: int) -> List[Tuple[str, float]]:  # noqa: E501
    """Return accrued-liability components for ``year``.

    Args:
        year (int): Fiscal year (e.g. ``2006``).

    Returns:
        list[tuple[str, float]]: ``(category_name, amount_thousands)`` pairs
        with amounts expressed in **thousands** of USD.
    """

    return get_personal_injury_liability_components(year)


@_make_tool
def sum_amounts_tool(components: list[dict]) -> float:  # type: ignore[valid-type]
    """Sum the ``amount_thousands`` field across *components*.

    The parameter is typed as ``list[dict]`` to satisfy OpenAI’s JSON-Schema
    validator.  At runtime, each element may be:
        • a two-element *sequence* (``list``/``tuple``) – interpreted as
          ``(category_name, amount_thousands)``; or
        • a *mapping* with an ``amount``-like numeric entry (``amount``,
          ``amount_thousands``, or the string key ``"1"``).

    Args:
        components (list[dict]): Collection of component records (shape
            described above) whose monetary values are in **thousands** of
            USD.

    Returns:
        float: The arithmetic total of the component amounts (still in
            **thousands**), rounded to two decimals.
    """

    # Robust extraction of the numeric amount regardless of element shape
    def _extract_amount(item: Any) -> float:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            return float(item[1])
        if isinstance(item, dict):
            for key in ("amount_thousands", "amount", 1, "1"):
                if key in item:
                    return float(item[key])
        raise ValueError(
            "Each component must be a 2-tuple/list or dict containing an amount"
        )

    numeric_total = sum(_extract_amount(elem) for elem in components)
    return round(numeric_total, 2)


@_make_tool
def thousands_to_millions_tool(amount_thousands: float, decimals: int = 3) -> float:  # noqa: E501
    """Convert *thousands* → *millions* of USD.

    Args:
        amount_thousands (float): Monetary figure expressed in thousands of
            dollars.
        decimals (int, optional): Digits to keep after the decimal separator.
            Defaults to ``3``.

    Returns:
        float: The equivalent amount in millions of U.S. dollars.
    """

    return thousands_to_millions(amount_thousands, decimals)


@_make_tool
def get_depreciation_expense_tool(year: int) -> float:
    """Return the (irrelevant) depreciation expense for ``year``.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Depreciation expense in **millions** of USD.
    """

    return get_depreciation_expense(year)


@_make_tool
def get_environmental_reserve_tool(year: int) -> float:
    """Return the year-end environmental-reserve balance (irrelevant metric).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Reserve balance in **millions** of USD.
    """

    return get_environmental_reserve(year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:  # noqa: E501
    """Compute ``numerator / denominator`` rounded to *decimals* places.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value (must not be zero).
        decimals (int, optional): Number of decimal places in the result.
            Defaults to ``2``.

    Returns:
        float: The rounded ratio.
    """

    return compute_ratio(numerator, denominator, decimals)

###############################################################################
#  Registry – imported by ``agent_runner.py``                                 #
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    get_personal_injury_expense_components_tool,
    get_personal_injury_liability_components_tool,
    sum_amounts_tool,
    thousands_to_millions_tool,
    get_depreciation_expense_tool,
    get_environmental_reserve_tool,
    compute_ratio_tool,
]
