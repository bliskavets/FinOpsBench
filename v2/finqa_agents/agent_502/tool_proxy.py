from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose – as *smolagents* tools – every callable defined in *tools_augmented.py*.
Each wrapper simply forwards the invocation to the underlying implementation
but provides a fully-specified Google-style docstring so that
`smolagents.tools.tool` can build a JSON schema without raising
`DocstringParsingException`.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool  # type: ignore

import tools_augmented as _t

################################################################################
# Primary tools – required for the optimal solution
################################################################################


@_make_tool
def list_payment_categories_tool() -> List[str]:
    """Return all payment category names stored in the database.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """

    return _t.list_payment_categories()


@_make_tool
def get_payment_amount_tool(category_name: str, year: int) -> float:
    """Return the aggregated payment amount for *category_name* in *year*.

    Args:
        category_name: The payment category, e.g. "deferred acquisition payments".
        year: Calendar year for which the amount is requested (e.g. ``2019``).

    Returns:
        The payment amount expressed in millions of USD.
    """

    return _t.get_payment_amount(category_name, year)


@_make_tool
def calculate_absolute_difference_tool(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the absolute value of the difference between *a* and *b*.

    Args:
        a: First numeric operand.
        b: Second numeric operand.

    Returns:
        ``|a − b|`` as a float.
    """

    return _t.calculate_absolute_difference(a, b)


################################################################################
# Supplementary / distraction tools – exported for completeness
################################################################################


@_make_tool
def get_all_years_for_category_tool(category_name: str) -> List[int]:
    """List all years for which aggregated data exists for *category_name*.

    Args:
        category_name: The payment category to inspect.

    Returns:
        A list of integer years sorted in ascending order.
    """

    return _t.get_all_years_for_category(category_name)


@_make_tool
def list_subsidiaries_tool() -> List[str]:
    """Return all subsidiary entity names stored in the database.

    Returns:
        A list of subsidiary names (strings) sorted alphabetically.
    """

    return _t.list_subsidiaries()


@_make_tool
def get_subsidiary_payment_tool(subsidiary_name: str, category_name: str, year: int) -> float:
    """Return the payment booked by *subsidiary_name* for *category_name* in *year*.

    Args:
        subsidiary_name: The legal entity name of the subsidiary.
        category_name: The payment category (must exist in the DB).
        year: Calendar year of interest.

    Returns:
        The payment amount (millions of USD).
    """

    return _t.get_subsidiary_payment(subsidiary_name, category_name, year)


@_make_tool
def sum_numbers_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of the numeric *values*.

    Args:
        values: A list of numbers (int or float).

    Returns:
        The sum of the numbers as a float.
    """

    return _t.sum_numbers(values)


@_make_tool
def get_currency_rate_tool(year: int, currency_code: str) -> float:
    """Return the FX rate (*currency_code* → USD) stored for *year*.

    Args:
        year: Calendar year (e.g. 2020).
        currency_code: Three-letter ISO currency code, case-insensitive.

    Returns:
        The FX spot rate (float).
    """

    return _t.get_currency_rate(year, currency_code)


@_make_tool
def fetch_notes_metadata_tool(section_keyword: str) -> List[str]:
    """Fetch textual note sections whose *section* field contains *section_keyword*.

    Args:
        section_keyword: Substring to search for in the note *section* column.

    Returns:
        A list of matching text blobs (strings).  May be empty.
    """

    return _t.fetch_notes_metadata(section_keyword)


################################################################################
# Public export used by agent_runner.py
################################################################################

TOOLS = [
    # core tools
    list_payment_categories_tool,
    get_payment_amount_tool,
    calculate_absolute_difference_tool,
    # supplementary
    get_all_years_for_category_tool,
    list_subsidiaries_tool,
    get_subsidiary_payment_tool,
    sum_numbers_tool,
    get_currency_rate_tool,
    fetch_notes_metadata_tool,
]
