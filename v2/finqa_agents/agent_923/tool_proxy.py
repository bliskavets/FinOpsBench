from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *smolagents*-compatible Tool wrappers that the evaluation runner
(`agent_runner.py`) will import via the module-level variable ``TOOLS``.

Every public callable in ``tools_augmented.py`` that might reasonably be
useful to answer the task is wrapped below with the ``@_make_tool`` decorator
from *smolagents*.  The resulting objects embed the JSON schema that the LLM
agent needs in order to invoke the tools correctly at run-time.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw Python helpers from our augmented toolset -----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_receivable_categories,
    list_vendors_for_category,
    get_vendor_receivable_amount,
    get_total_receivable_by_date_category,
    aggregate_amounts,
    calculate_difference,
    get_other_financial_metric,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @tool so that smolagents can discover its schema -----
# ---------------------------------------------------------------------------

@_make_tool
def list_receivable_categories_tool() -> List[str]:
    """Return all receivable category names present in the ledger.

    Returns:
        A list of human-readable category names (e.g. "ComponentSale").
    """
    return list_receivable_categories()


@_make_tool
def list_vendors_for_category_tool(category_name: str) -> List[str]:
    """List vendors that appear in *any* receivable entry for the category.

    Args:
        category_name: Exact category name returned by
            ``list_receivable_categories_tool``.
    Returns:
        List of vendor names that have at least one receivable row in the
        specified category.
    """
    return list_vendors_for_category(category_name)


@_make_tool
def get_vendor_receivable_amount_tool(
    vendor_name: str, category_name: str, report_date: str
) -> int:
    """Fetch the receivable amount (in millions) for a vendor/date/category.

    Args:
        vendor_name: Human-readable vendor name (e.g. "Pacific Assembly Ltd.").
        category_name: Receivable category (e.g. "ComponentSale").
        report_date: ISO date ``YYYY-MM-DD`` (e.g. "2005-09-24").
    Returns:
        Integer amount in millions of USD.
    """
    return get_vendor_receivable_amount(vendor_name, category_name, report_date)


@_make_tool
def get_total_receivable_by_date_category_tool(
    report_date: str, category_name: str
) -> int:
    """Return the aggregate receivable across *all* vendors for a date/category.

    Args:
        report_date: ISO date ``YYYY-MM-DD``.
        category_name: Receivable category name.
    Returns:
        Aggregate amount in millions of USD.
    """
    return get_total_receivable_by_date_category(report_date, category_name)


@_make_tool
def aggregate_amounts_tool(amounts: List[int]) -> int:
    """Sum a list of amounts (in millions).

    Args:
        amounts: List of integer amounts.
    Returns:
        Arithmetic sum expressed in the same units.
    """
    return aggregate_amounts(amounts)


@_make_tool
def calculate_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute the difference ``newer_amount − older_amount`` (millions).

    Args:
        newer_amount: More recent value (millions).
        older_amount: Older value (millions).
    Returns:
        Difference (millions).
    """
    return calculate_difference(newer_amount, older_amount)


@_make_tool
def get_other_financial_metric_tool(report_date: str, metric_name: str) -> float:
    """Retrieve an unrelated financial metric (noise tool).

    Args:
        report_date: ISO date ``YYYY-MM-DD``.
        metric_name: Name of the metric (e.g. "QuickRatio").
    Returns:
        Metric value as ``float``.
    """
    return get_other_financial_metric(report_date, metric_name)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py ----------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_receivable_categories_tool,
    list_vendors_for_category_tool,
    get_vendor_receivable_amount_tool,
    get_total_receivable_by_date_category_tool,
    aggregate_amounts_tool,
    calculate_difference_tool,
    get_other_financial_metric_tool,  # intentionally included although noisy
]
