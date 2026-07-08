"""tool_proxy.py – expose domain-specific helper functions to *smolagents*

Every wrapper is decorated with ``@_make_tool`` so that *smolagents* can
infer an OpenAI-compatible JSON schema.  The only subtlety is that the
library **requires Google-style docstrings** in which *every* argument is
explicitly documented.  We therefore provide concise Google-style
signatures below.
"""
from __future__ import annotations

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level implementations from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_rental_categories,
    get_rental_expense,
    get_rental_expense_breakdown,
    compute_sum,
    compute_percentage_change,
)

###############################################################################
# Wrappers – each with a **Google-style** docstring that lists *all* params.
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name contained in the synthetic database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def list_rental_categories_tool() -> List[str]:
    """Return all rental-expense category names present in the database.

    Returns:
        A list of category names (e.g. ``["warehouse", "equipment", "office"]``).
    """

    return list_rental_categories()


@_make_tool
def get_rental_expense_tool(company_name: str, year: int, category: str) -> float:  # noqa: D401
    """Fetch the rental expense for a single *company × year × category* slice.

    Args:
        company_name: Exact company name (case-insensitive).
        year: Fiscal year, e.g. ``2007``.
        category: Rental-expense category, e.g. ``"warehouse"`` (case-insensitive).

    Returns:
        The expense amount in *millions* of U.S. dollars rounded to one decimal.
    """

    return get_rental_expense(company_name, year, category)


@_make_tool
def get_rental_expense_breakdown_tool(company_name: str, year: int) -> Dict[str, float]:  # noqa: E501
    """Return category-level rental-expense amounts for one company and year.

    Args:
        company_name: Company whose data are requested (case-insensitive).
        year: Fiscal year of interest, e.g. ``2006``.

    Returns:
        A mapping ``{category_name: amount_millions}`` with values rounded to
        one decimal place.
    """

    return get_rental_expense_breakdown(company_name, year)


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of the supplied numbers.

    Args:
        numbers: A list of numeric values (floats or ints).

    Returns:
        The total of *numbers* rounded to one decimal place.
    """

    return compute_sum(numbers)


@_make_tool
def compute_percentage_change_tool(
    old_value: float,
    new_value: float,
    *,
    as_string: bool = False,
) -> Union[float, str]:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Comparison value.
        as_string: If ``True`` the result is rounded to the nearest integer and
            suffixed with "%" (e.g. ``"47%"``). If ``False`` a raw float is
            returned.

    Returns:
        Either a ``float`` or ``str`` depending on *as_string*.
    """

    return compute_percentage_change(old_value, new_value, as_string=as_string)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_companies_tool,
    list_rental_categories_tool,
    get_rental_expense_tool,
    get_rental_expense_breakdown_tool,
    compute_sum_tool,
    compute_percentage_change_tool,
]
