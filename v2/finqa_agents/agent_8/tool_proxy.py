from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible wrappers around every public helper function in
`tools_augmented.py`.  Each wrapper is decorated with `@_make_tool` so that
`smolagents` can auto-generate JSON schemas for arguments / return values.

The list `TOOLS` is imported by `agent_runner.py` and therefore **must** include
all wrappers defined here (order is not important).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_payment_categories,
    get_category_id,
    list_year_labels,
    get_year_id,
    get_amount,
    get_average_amount_for_category,
    compute_percentage_decrease,
    compute_percentage_increase,
    format_percentage,
)

###############################################################################
# Core numeric / calculation helpers
###############################################################################


@_make_tool
def compute_percentage_decrease_tool(former_value: float, later_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage *decrease* from ``former_value`` to ``later_value``.

    Args:
        former_value: Baseline amount (e.g. 34.8).
        later_value:  Amount at the subsequent date (e.g. 1.2).

    Returns:
        The percentage decrease, expressed as a positive float when
        ``later_value`` < ``former_value``; negative otherwise.
    """

    return compute_percentage_decrease(former_value, later_value)


@_make_tool
def compute_percentage_increase_tool(former_value: float, later_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage *increase* from ``former_value`` to ``later_value``.

    Provided mainly as a distractor – it is **not** required for obtaining the
    final answer, but it is part of the publicly exposed tool surface.

    Args:
        former_value: Baseline amount.
        later_value:  Amount at the later date.

    Returns:
        Percentage increase from ``former_value`` to ``later_value``.
    """

    return compute_percentage_increase(former_value, later_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 2) -> str:  # noqa: D401
    """Format ``value`` as a human-readable percentage string.

    Args:
        value:    Numeric percentage (e.g. 12.345).
        decimals: Number of decimal places to include (default 2).

    Returns:
        A string such as "12.35%".
    """

    return format_percentage(value, decimals)

###############################################################################
# Database access helpers
###############################################################################


@_make_tool
def get_amount_tool(category_id: int, year_id: int) -> float:  # noqa: D401
    """Retrieve the monetary amount for a (category, year) combination.

    Args:
        category_id: Internal identifier of the payment category.
        year_id:     Internal identifier of the year label.

    Returns:
        Cash amount (in millions of USD).
    """

    return get_amount(category_id, year_id)


@_make_tool
def get_average_amount_for_category_tool(category_name: str) -> float:  # noqa: D401,E501
    """Return the arithmetic mean of all yearly amounts for ``category_name``.

    Args:
        category_name: Exact (case-sensitive) name of the payment category.

    Returns:
        Arithmetic mean (in millions USD) across all years for the category.
    """

    return get_average_amount_for_category(category_name)


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Translate a payment-category *name* to its internal numeric identifier.

    Args:
        category_name: Exact name of the category as stored in the DB.

    Returns:
        Surrogate key (`category_id`) for the supplied category.
    """

    return get_category_id(category_name)


@_make_tool
def get_year_id_tool(year_label: str) -> int:  # noqa: D401
    """Translate a textual year label (e.g. "2011") to its internal identifier.

    Args:
        year_label: Year label such as "2011" or "thereafter".

    Returns:
        Surrogate key (`year_id`) corresponding to the label.
    """

    return get_year_id(year_label)

###############################################################################
# Listing helpers – no parameters, so simple docstrings suffice
###############################################################################


@_make_tool
def list_payment_categories_tool() -> List[str]:  # noqa: D401
    """List every payment-category name present in the database."""

    return list_payment_categories()


@_make_tool
def list_year_labels_tool() -> List[str]:  # noqa: D401
    """List every textual year label available in the database."""

    return list_year_labels()

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    compute_percentage_decrease_tool,
    compute_percentage_increase_tool,  # distractor
    format_percentage_tool,
    get_amount_tool,
    get_average_amount_for_category_tool,  # distractor
    get_category_id_tool,
    get_year_id_tool,
    list_payment_categories_tool,
    list_year_labels_tool,
]
