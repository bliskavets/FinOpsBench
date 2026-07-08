from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same *business-logic* helpers defined in ``tools_augmented.py`` but
wrapped with ``@_make_tool`` so they are compatible with the *smolagents*
`ToolCallingAgent`.  A global variable ``TOOLS`` is exported and consumed by
``agent_runner.py``.
"""

from typing import List, Tuple, Dict, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_expense_categories,
    find_category_id,
    fuzzy_find_categories,
    get_severance_expense_amount,
    get_severance_expense,
    get_misc_expense,
    get_benefit_payment_row,
    compute_percentage,
)

###############################################################################
#  Core tools – required for the shortest reasoning path                      #
###############################################################################


@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return every expense-category name stored inside the database.

    Args:
        None

    Returns:
        List[str]: Alphabetically sorted list of category names (case preserved).
    """

    return list_all_expense_categories()


@_make_tool
def find_category_id_tool(category_name: str) -> int:
    """Translate an expense *category_name* into its internal numeric identifier.

    Args:
        category_name (str): Expense category name.  Comparison is case-insensitive.

    Returns:
        int: Primary-key ``id`` associated with *category_name*.
    """

    return find_category_id(category_name)


@_make_tool
def fuzzy_find_categories_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return every category whose name contains the supplied *keyword*.

    Args:
        keyword (str): Sub-string to search for within category names (case-insensitive).

    Returns:
        List[Tuple[int, str]]: Sorted list of ``(id, name)`` tuples.
    """

    return fuzzy_find_categories(keyword)


@_make_tool
def get_severance_expense_amount_tool(year: int, category_id: int) -> float:
    """Return the severance amount (in thousands USD) for ``(year, category_id)``.

    Args:
        year (int): Fiscal year to query, e.g. ``2009``.
        category_id (int): Numeric identifier obtained from :pyfunc:`find_category_id_tool`.

    Returns:
        float: Amount in thousands of U.S. dollars.
    """

    return get_severance_expense_amount(year, category_id)


@_make_tool
def get_severance_expense_tool(year: int, category_name: str) -> float:
    """Convenience wrapper that internally resolves *category_name* and returns the amount.

    Args:
        year (int): Fiscal year of interest.
        category_name (str): Human-readable category name (case-insensitive).

    Returns:
        float: Amount in thousands of U.S. dollars.
    """

    return get_severance_expense(year, category_name)

###############################################################################
#  Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def get_misc_expense_tool(year: int, expense_type: str) -> float:
    """Return a miscellaneous (largely irrelevant) expense figure.

    Args:
        year (int): Fiscal year to query.
        expense_type (str): Expense type, e.g. ``"travel"``.

    Returns:
        float: Amount in thousands of U.S. dollars.
    """

    return get_misc_expense(year, expense_type)


@_make_tool
def get_benefit_payment_row_tool(year: int) -> Dict[str, float]:
    """Return benefit-payment data for the requested *year* (distractor).

    Args:
        year (int): Fiscal year to query.

    Returns:
        Dict[str, float]: Mapping with keys ``benefit_payments``, ``expected_subsidy``
        and ``net_benefit``.
    """

    return get_benefit_payment_row(year)


@_make_tool
def compute_percentage_tool(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Convert the ratio ``part / whole`` into a human-readable percentage string.

    Args:
        part (Union[int, float]): Numerator of the ratio.
        whole (Union[int, float]): Denominator of the ratio.  Must be non-zero.
        decimals (int, optional): Number of decimal places to include.  Defaults to ``1``.

    Returns:
        str: Formatted percentage string such as ``"2.6%"``.
    """

    return compute_percentage(part, whole, decimals)

###############################################################################
#  Public export – the list consumed by ``agent_runner.py``                    #
###############################################################################

TOOLS = [
    list_all_expense_categories_tool,
    find_category_id_tool,
    fuzzy_find_categories_tool,
    get_severance_expense_amount_tool,
    get_severance_expense_tool,
    get_misc_expense_tool,        # distraction
    get_benefit_payment_row_tool, # distraction
    compute_percentage_tool,
]
