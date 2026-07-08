from __future__ import annotations

"""tool_proxy.py
Expose the database-helper functions implemented in *tools_augmented.py* as
*smolagents*-compatible tools so they can be used by the LLM agent imported in
`agent_runner.py`.

Each wrapper is decorated with `@_make_tool`, which lets *smolagents* discover
its signature and automatically generate the JSON schema required for the
OpenAI tool-calling protocol.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_maturity_labels as _list_maturity_labels,
    get_maturity_amount as _get_maturity_amount,
    list_debt_categories as _list_debt_categories,
    list_metrics_for_category as _list_metrics_for_category,
    get_debt_amount as _get_debt_amount,
    compute_percentage as _compute_percentage,
    list_adjustments as _list_adjustments,
    get_adjustment_amount as _get_adjustment_amount,
)

###############################################################################
# Core tools – required to answer the target question                         #
###############################################################################

@_make_tool
def list_maturity_labels() -> List[str]:
    """Return every label stored in the company’s maturities schedule.

    Returns:
        A list of maturity-schedule labels, e.g. ["2008", "total_maturities", …].
    """
    return _list_maturity_labels()


@_make_tool
def get_maturity_amount(label: str) -> Optional[int]:
    """Fetch the amount (in thousands USD) for a specific maturity *label*.

    Args:
        label: The maturity label to look up (case-insensitive), such as
            "total_maturities" or a year like "2009".

    Returns:
        The numeric amount (thousands USD) if the label exists, otherwise None.
    """
    return _get_maturity_amount(label)


@_make_tool
def list_debt_categories() -> List[str]:
    """List every debt-category name stored in the database.

    Returns:
        A list of debt category names, e.g. ["Senior Notes Payable and Other Debt", …].
    """
    return _list_debt_categories()


@_make_tool
def list_metrics_for_category(category_name: str) -> List[str]:
    """Return the metric identifiers recorded for a debt *category_name*.

    Args:
        category_name: Debt category whose metrics you want to inspect (case-insensitive).

    Returns:
        A list of metric identifiers such as ["total", "face_value"].
    """
    return _list_metrics_for_category(category_name)


@_make_tool
def get_debt_amount(category_name: str, metric: str = "total") -> Optional[int]:
    """Retrieve the amount (in thousands USD) for *metric* of *category_name*.

    Args:
        category_name: The debt category to query (case-insensitive).
        metric:        Metric within the category – defaults to "total".

    Returns:
        The requested amount (thousands USD) if present, else None.
    """
    return _get_debt_amount(category_name, metric)


@_make_tool
def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute (numerator / denominator) × 100 and return it as a percentage string.

    Args:
        numerator:   The value to be divided by *denominator*.
        denominator: Divisor – must be non-zero.
        decimals:    Number of decimal places to keep (default 1).

    Returns:
        Percentage formatted with a trailing "%", e.g. "99.6%".
    """
    return _compute_percentage(numerator, denominator, decimals)

###############################################################################
# Distractor tools – included for completeness                               #
###############################################################################

@_make_tool
def list_adjustments() -> List[str]:
    """Return all adjustment entry names stored in the *adjustments* table.

    Returns:
        A list of adjustment names.
    """
    return _list_adjustments()


@_make_tool
def get_adjustment_amount(name: str) -> Optional[int]:
    """Retrieve the numeric amount for a specific adjustment (distractor).

    Args:
        name: The adjustment entry whose amount should be fetched.

    Returns:
        The adjustment amount (could be negative) or None if not found.
    """
    return _get_adjustment_amount(name)

###############################################################################
# Export the tool list so that `agent_runner.py` can import it                #
###############################################################################

TOOLS = [
    list_maturity_labels,
    get_maturity_amount,
    list_debt_categories,
    list_metrics_for_category,
    get_debt_amount,
    compute_percentage,
    # distractors
    list_adjustments,
    get_adjustment_amount,
]
