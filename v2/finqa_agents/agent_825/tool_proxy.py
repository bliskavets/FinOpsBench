from __future__ import annotations

"""tool_proxy.py – exposes the same helper functions found in *tools_augmented.py*
wrapped with the `@tool` decorator expected by *smolagents*.

A list named `TOOLS` is exported and imported by *agent_runner.py* to build the
ToolCallingAgent.
"""

from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Import the *raw* helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_details,
    get_categories_by_type,
    list_payment_periods,
    describe_payment_period,
    get_payment_amount,
    get_average_interest_rate_on_debt,
    list_recent_refinancing_transactions,
)

# ---------------------------------------------------------------------------
# 2️⃣  Import the decorator that turns a plain function into a *smolagents* tool.
#     Provide a graceful fallback so that the file can still be imported even
#     if the evaluation environment lacks the smolagents package (e.g. during
#     static analysis or unit-testing without external deps).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – make import-time robust

    def _make_tool(fn):  # type: ignore
        """Fallback decorator that returns the function unchanged when
        *smolagents* is unavailable.  This keeps import side-effects minimal
        while still letting type-checkers succeed.
        """

        return fn

# ---------------------------------------------------------------------------
# 3️⃣  Wrap every public helper so that *smolagents* can auto-generate JSON
#     schemas from the docstrings.
# ---------------------------------------------------------------------------


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every obligation category name present in the disclosure table.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """

    return list_obligation_categories()


@_make_tool
def get_category_details_tool(category_name: str) -> Dict[str, str]:
    """Retrieve metadata describing a specific obligation category.

    Args:
        category_name: Exact textual name as returned by
            `list_obligation_categories_tool`.

    Returns:
        Dict with keys:
            • obligation_type – high-level grouping such as "debt", "lease", ...
            • notes            – free-text disclosure notes.
    """

    return get_category_details(category_name)


@_make_tool
def get_categories_by_type_tool(obligation_type: str) -> List[str]:
    """List all obligation categories that share the same obligation_type.

    Args:
        obligation_type: Value such as "debt", "lease".

    Returns:
        Alphabetically sorted list of category names.
    """

    return get_categories_by_type(obligation_type)


@_make_tool
def list_payment_periods_tool() -> List[str]:
    """Return the canonical labels for every payment-period bucket."""

    return list_payment_periods()


@_make_tool
def describe_payment_period_tool(label: str) -> Dict[str, Optional[int]]:  # type: ignore
    """Describe the fiscal-year boundaries for a period bucket.

    Args:
        label: A period label obtained from `list_payment_periods_tool`.

    Returns:
        Dict mapping start_fy / end_fy (integers or None).
    """

    return describe_payment_period(label)


@_make_tool
def get_payment_amount_tool(category_name: str, period_label: str) -> float:
    """Return the dollar amount (in millions) scheduled for a category/period.

    Args:
        category_name: Obligation category name.
        period_label:  Time-bucket label (e.g. "fiscal_2023_2024").

    Returns:
        Monetary amount expressed in millions of dollars.
    """

    return get_payment_amount(category_name, period_label)


# --------------------  Decoy / informational tools -------------------------

@_make_tool
def get_average_interest_rate_on_debt_tool() -> float:
    """Weighted-average coupon on outstanding debt (informational)."""

    return get_average_interest_rate_on_debt()


@_make_tool
def list_recent_refinancing_transactions_tool() -> List[Dict[str, str]]:
    """Provide summaries of recent debt-refinancing transactions (decoy)."""

    return list_recent_refinancing_transactions()


# ---------------------------------------------------------------------------
# 4️⃣  Aggregate every wrapped function into the TOOLS list that agent_runner.py
#     expects to import.
# ---------------------------------------------------------------------------

TOOLS = [
    list_obligation_categories_tool,
    get_category_details_tool,
    get_categories_by_type_tool,
    list_payment_periods_tool,
    describe_payment_period_tool,
    get_payment_amount_tool,
    get_average_interest_rate_on_debt_tool,
    list_recent_refinancing_transactions_tool,
]
