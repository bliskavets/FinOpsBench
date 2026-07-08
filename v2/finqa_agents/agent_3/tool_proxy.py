from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
so that they can be consumed by a smolagents `ToolCallingAgent`.

The runner script (`agent_runner.py`) simply imports the list `TOOLS` from this
module, so we –––
1. Ensure the underlying SQLite database exists (create it on-the-fly if
   necessary).
2. Wrap every helper with the `@smolagents.tools.tool` decorator so the agent
   can call it via the function-calling API.
3. Export the decorated callables in the `TOOLS` list (order does not matter
   but we keep a logical grouping).
"""

from pathlib import Path
from typing import List, Tuple

import synthetic_db_generator_augmented
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite database is present so that tool functions work
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_database_augmented.db")
if not _DB_PATH.exists():  # create deterministically – no randomness involved
    synthetic_db_generator_augmented.create_db(_DB_PATH)

# ---------------------------------------------------------------------------
# Import *raw* helper functions that actually perform the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_balance_for_category_on_date,
    get_total_cash_and_investments,
    list_categories_by_classification,
    calculate_percentage,
    sum_balances_for_classification,
    get_report_metadata,
    get_balance_growth,
)

# ---------------------------------------------------------------------------
# Decorated wrappers (these are what smolagents will expose to the LLM)
# ---------------------------------------------------------------------------


@_make_tool
def get_balance_for_category_on_date_tool(category_name: str, date_iso: str) -> float:
    """Return the balance (in USD millions) for *category_name* on *date_iso*.

    Args:
        category_name: Exact category text, e.g. "available-for-sale investments".
        date_iso: Statement date in ISO format YYYY-MM-DD, e.g. "2012-12-29".
    Returns:
        Numeric balance (float, millions of USD).
    """
    return get_balance_for_category_on_date(category_name, date_iso)


@_make_tool
def get_total_cash_and_investments_tool(date_iso: str) -> float:
    """Return the Total Cash & Investments figure for *date_iso*.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
    Returns:
        Amount (float, millions of USD) for the aggregate line item.
    """
    return get_total_cash_and_investments(date_iso)


@_make_tool
def list_categories_by_classification_tool(classification: str = "asset") -> List[str]:
    """List all category names that belong to *classification*.

    Args:
        classification: High-level bucket such as "asset" or "liability".
    Returns:
        A list of category names ordered alphabetically.
    """
    return list_categories_by_classification(classification)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, round_to_int: bool = True) -> str:
    """Compute part / whole × 100 and format as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        round_to_int: If True, round to nearest integer before formatting.
    Returns:
        Percentage string such as "53%" or "53.21%".
    """
    return calculate_percentage(part, whole, round_to_int=round_to_int)


@_make_tool
def sum_balances_for_classification_tool(date_iso: str, classification: str = "asset") -> float:
    """Aggregate balances for *classification* on *date_iso*.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
        classification: Classification bucket to aggregate (default "asset").
    Returns:
        Sum of balances (float, millions of USD).
    """
    return sum_balances_for_classification(date_iso, classification)


@_make_tool
def get_report_metadata_tool(date_iso: str) -> Tuple[int, int]:
    """Return (fiscal_year, quarter) for the specified statement date.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
    Returns:
        Tuple of two ints: (fiscal_year, quarter).
    """
    return get_report_metadata(date_iso)


@_make_tool
def get_balance_growth_tool(category_name: str, start_date: str, end_date: str) -> str:
    """Compute percentage growth for *category_name* between two dates.

    Args:
        category_name: Category to analyse.
        start_date: Start date in ISO format YYYY-MM-DD.
        end_date: End date in ISO format YYYY-MM-DD.
    Returns:
        Percentage growth formatted as a string, e.g. "12.34%".
    """
    return get_balance_growth(category_name, start_date, end_date)


# ---------------------------------------------------------------------------
# Public export consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_balance_for_category_on_date_tool,
    get_total_cash_and_investments_tool,
    list_categories_by_classification_tool,
    calculate_percentage_tool,
    sum_balances_for_classification_tool,
    get_report_metadata_tool,
    get_balance_growth_tool,
]
