"""tool_proxy.py

This module exposes the *exact* same callable surfaces as tools_augmented.py
but wrapped with the `@_make_tool` decorator from HuggingFace's *smolagents*
package.  The list of decorated callables is provided via the public variable
`TOOLS`, which is what `agent_runner.py` imports.

Keeping this file completely separate from *agent.py* ensures that users can
plug-in their own orchestration logic (like the example in *agent_runner.py*)
without depending on our reference agent implementation.
"""
from __future__ import annotations

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the domain-specific helper functions that actually do the work.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories_by_classification,
    get_yearly_balance,
    compute_percentage_change,
    get_business_segments_for_category,
    get_years_with_balances,
    get_all_yearly_balances,
)

# ---------------------------------------------------------------------------
# Thin wrappers so *smolagents* can auto-generate JSON function schemas.
# ---------------------------------------------------------------------------


@_make_tool
def list_categories_by_classification_tool(classification: str) -> List[str]:
    """Return all category names that fall under *classification*.

    Args:
        classification: Umbrella label such as "lending commitments".
    Returns:
        Alphabetically-sorted list of category names belonging to *classification*.
    """

    return list_categories_by_classification(classification)


@_make_tool
def get_yearly_balance_tool(category_name: str, fiscal_year: int) -> int:
    """Return the balance (in USD millions) for *category_name* in *fiscal_year*.

    Args:
        category_name: Exact category text (case-insensitive).
        fiscal_year: Four-digit fiscal year (e.g. 2018).
    Returns:
        Balance expressed in millions of USD.
    """

    return get_yearly_balance(category_name, fiscal_year)


@_make_tool
def compute_percentage_change_tool(current_amount: int, previous_amount: int, decimals: int = 1) -> str:
    """Compute the percentage change from *previous_amount* ➞ *current_amount*.

    Args:
        current_amount: The more recent value.
        previous_amount: The older comparison value.
        decimals: How many decimal places to include (default 1).
    Returns:
        Percentage change formatted with a trailing percent sign, e.g. "3.4%".
    """

    return compute_percentage_change(current_amount, previous_amount, decimals)


@_make_tool
def get_business_segments_for_category_tool(category_name: str) -> List[str]:
    """List the business segments mapped to *category_name*.

    Args:
        category_name: Exact category text.
    Returns:
        List of segment names.
    """

    return get_business_segments_for_category(category_name)


@_make_tool
def get_years_with_balances_tool(category_name: str) -> List[int]:
    """Return the fiscal years for which balances exist for *category_name*.

    Args:
        category_name: Exact category text.
    Returns:
        Sorted list of four-digit fiscal years.
    """

    return get_years_with_balances(category_name)


@_make_tool
def get_all_yearly_balances_tool(category_name: str) -> Dict[int, int]:
    """Return a mapping of {year: amount_millions} for *category_name*.

    Args:
        category_name: Exact category text.
    Returns:
        Dictionary where keys = fiscal years and values = balances in USD millions.
    """

    return get_all_yearly_balances(category_name)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_categories_by_classification_tool,
    get_yearly_balance_tool,
    compute_percentage_change_tool,
    get_business_segments_for_category_tool,
    get_years_with_balances_tool,
    get_all_yearly_balances_tool,
]
