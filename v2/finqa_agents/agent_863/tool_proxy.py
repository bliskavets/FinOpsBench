from __future__ import annotations

"""
Proxy module that exposes the finance-database helper functions as
*smolagents*-compatible **Tool** objects.  The list ``TOOLS`` is imported by
``agent_runner.py`` to assemble a ``ToolCallingAgent``.

Every wrapper merely forwards the call to its counterpart in
``tools_augmented.py`` while providing a detailed, Google-style docstring so
that *smolagents* can auto-generate a JSON schema for the function
(arguments must be explicitly documented).
"""

from typing import List, Optional

from tools_augmented import (
    list_available_categories,
    list_period_labels,
    get_category_id,
    get_period_id,
    get_payment_amount,
    get_sum_all_categories_for_period,
    calculate_decrease_amount,
    calculate_percentage_of_value,
    convert_millions_to_thousands,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper functions (decorated so they become *smolagents* Tool objects)      #
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return every lease-payment category stored in the database.

    Args:
        None
    Returns:
        A list of human-readable category names (e.g., ``["Operating", "Finance", …]``).
    """

    return list_available_categories()


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels present in the database.

    Args:
        None
    Returns:
        A list of period labels such as ``["2008", "2009", "later years", …]``.
    """

    return list_period_labels()


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Look up the *internal* database ID for a given lease-payment category.

    Args:
        category_name: Human-readable category name, e.g., ``"Operating"`` or
            ``"Finance"``.
    Returns:
        The integer surrogate ID if the category exists, otherwise ``None``.
    """

    return get_category_id(category_name)


@_make_tool
def get_period_id_tool(period_label: str) -> Optional[int]:
    """Look up the *internal* database ID for a specific period label.

    Args:
        period_label: Label identifying the period, e.g., ``"2009"`` or
            ``"later years"``.
    Returns:
        The integer surrogate ID for the period or ``None`` when absent.
    """

    return get_period_id(period_label)


@_make_tool
def get_payment_amount_tool(period_id: int, category_id: int) -> Optional[float]:
    """Fetch the lease-payment amount (USD *millions*) for a (period, category).

    Args:
        period_id: Surrogate ID obtained via :pyfunc:`get_period_id_tool`.
        category_id: Surrogate ID obtained via :pyfunc:`get_category_id_tool`.
    Returns:
        Monetary figure in *millions* of dollars, or ``None`` if not found.
    """

    return get_payment_amount(period_id, category_id)


@_make_tool
def get_sum_all_categories_for_period_tool(period_id: int) -> Optional[float]:
    """Return the *aggregate* payments across **all** categories for a period.

    Args:
        period_id: Surrogate period ID (see :pyfunc:`get_period_id_tool`).
    Returns:
        Sum of payments (USD millions) or ``None`` when the period is missing.
    """

    return get_sum_all_categories_for_period(period_id)


@_make_tool
def calculate_decrease_amount_tool(initial_amount: float, subsequent_amount: float) -> float:
    """Compute the *absolute* decrease between two monetary amounts.

    Args:
        initial_amount: The starting figure.
        subsequent_amount: The later figure.
    Returns:
        ``initial_amount - subsequent_amount`` (can be negative if an increase).
    """

    return calculate_decrease_amount(initial_amount, subsequent_amount)


@_make_tool
def calculate_percentage_of_value_tool(part: float, whole: float) -> float:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value – the portion to be expressed as a percentage.
        whole: Denominator value – must be non-zero.
    Returns:
        ``(part / whole) * 100``.
    """

    return calculate_percentage_of_value(part, whole)


@_make_tool
def convert_millions_to_thousands_tool(amount_millions: float) -> float:
    """Convert a monetary value from *millions* to *thousands* of USD.

    Args:
        amount_millions: Amount expressed in millions of dollars.
    Returns:
        The same amount expressed in **thousands** of dollars.
    """

    return convert_millions_to_thousands(amount_millions)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_available_categories_tool,
    list_period_labels_tool,
    get_category_id_tool,
    get_period_id_tool,
    get_payment_amount_tool,
    get_sum_all_categories_for_period_tool,
    calculate_decrease_amount_tool,
    calculate_percentage_of_value_tool,
    convert_millions_to_thousands_tool,
]