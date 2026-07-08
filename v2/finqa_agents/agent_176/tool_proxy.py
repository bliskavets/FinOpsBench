from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the **exact** same tools that exist in `tools_augmented.py` but wrapped
with the `@smolagents.tools.tool` decorator so that *smolagents* can discover
argument types / docstrings and call them via the OpenAI tool-calling API.

A small helper makes sure the SQLite database required by those tools is
present before any call is executed.
"""

from pathlib import Path
from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB is built *once* at import-time
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db
from tools_augmented import _DB_PATH  # expected DB location


def _ensure_database() -> None:
    """Create / rebuild the augmented DB if it is missing or suspiciously small."""

    if (not _DB_PATH.exists()) or (_DB_PATH.stat().st_size < 1024):
        _DB_PATH.unlink(missing_ok=True)  # remove half-baked file, if any
        build_augmented_db(str(_DB_PATH))


_ensure_database()  # run the check immediately

# ---------------------------------------------------------------------------
# Import the *real* business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_percentage,
    compute_difference,
    get_all_quarterly_expenses,
    get_average_quarterly_expense,
    get_quarterly_expense,
    get_yearly_expense,
    list_all_categories,
    list_categories_above_threshold,
    list_years_for_category,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Return what percentage *part* represents of *whole*.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.

    Returns:
        The percentage value as a float (e.g. **8.6** for *8.6%*).
    """

    return calculate_percentage(part, whole)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute a simple arithmetic difference (*new_value − old_value*).

    Args:
        new_value: The more recent or larger value.
        old_value: The older or baseline value.

    Returns:
        The arithmetic difference (can be negative).
    """

    return compute_difference(new_value, old_value)


@_make_tool
def get_all_quarterly_expenses_tool(category: str, year: int) -> Dict[int, float]:
    """Return all 4 quarterly amounts for *category* in *year*.

    Args:
        category: Expense category name (e.g., "fuel").
        year: Fiscal year of interest (e.g., 2012).

    Returns:
        A mapping where keys are quarter numbers (1-4) and values are the
        amounts in millions of USD.
    """

    return get_all_quarterly_expenses(category, year)


@_make_tool
def get_average_quarterly_expense_tool(category: str, year: int) -> float:
    """Return the average quarterly expense for *category* in *year*.

    Args:
        category: Expense category name.
        year: Fiscal year (e.g., 2011).

    Returns:
        The average of the four quarterly expenses (millions of USD).
    """

    return get_average_quarterly_expense(category, year)


@_make_tool
def get_quarterly_expense_tool(category: str, year: int, quarter: int) -> float:
    """Return the expense recorded for a single quarter.

    Args:
        category: Expense category name (e.g., "fuel").
        year: Fiscal year (e.g., 2012).
        quarter: Quarter number (1, 2, 3 or 4).

    Returns:
        The expense amount for the specified quarter (millions of USD).
    """

    return get_quarterly_expense(category, year, quarter)


@_make_tool
def get_yearly_expense_tool(category: str, year: int) -> float:
    """Return the annual total expense for *category* and *year*.

    Args:
        category: Expense category name (e.g., "total").
        year: Fiscal year (e.g., 2012).

    Returns:
        The annual total (sum of four quarters) in millions of USD.
    """

    return get_yearly_expense(category, year)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return a sorted list of every expense category present in the ledger.

    Args:
        None

    Returns:
        Alphabetically-sorted list of category names.
    """

    return list_all_categories()


@_make_tool
def list_categories_above_threshold_tool(year: int, threshold: float) -> List[str]:
    """Return categories whose **annual** total exceeds *threshold*.

    Args:
        year: Fiscal year considered (e.g., 2012).
        threshold: Threshold expressed in millions of USD.

    Returns:
        List of category names whose yearly expenses exceed the threshold.
    """

    return list_categories_above_threshold(year, threshold)


@_make_tool
def list_years_for_category_tool(category: str) -> List[int]:
    """Return every fiscal year for which data exist for *category*.

    Args:
        category: Expense category name.

    Returns:
        Sorted list of years (e.g., [2010, 2011, 2012, 2013]).
    """

    return list_years_for_category(category)


# ---------------------------------------------------------------------------
# Public list imported by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    calculate_percentage_tool,
    compute_difference_tool,
    get_all_quarterly_expenses_tool,
    get_average_quarterly_expense_tool,
    get_quarterly_expense_tool,
    get_yearly_expense_tool,
    list_all_categories_tool,
    list_categories_above_threshold_tool,
    list_years_for_category_tool,
]
