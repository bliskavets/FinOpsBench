from __future__ import annotations

"""Proxy module that wraps the functions in *tools_augmented.py* so that they
can be consumed by the smol-agents framework.

agent_runner.py expects this module to expose a list named **TOOLS** that
contains *smolagents.tools.Tool* objects.  Each wrapper below forwards the
call to the underlying implementation but provides a richly-annotated
docstring so that *smolagents* can auto-generate a JSON schema for the
arguments.
"""

from typing import List

# ---------------------------------------------------------------------------
# Business-logic functions that do the real work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_available_years_for_category,
    get_yearly_expense,
    compute_percentage_change,
    format_as_percentage,
    get_quarterly_expense,
    get_total_lease_payment,
)

# ---------------------------------------------------------------------------
# Import the decorator that converts a plain function into a Tool object
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline / unit-test fallback

    def _make_tool(fn):  # type: ignore
        """Fallback no-op decorator when *smolagents* is not installed."""

        return fn

# ---------------------------------------------------------------------------
# Tool wrappers – one per public function in *tools_augmented.py*
# ---------------------------------------------------------------------------


@_make_tool
def list_expense_categories_tool(only_operating: bool = False) -> List[str]:
    """Return the names of expense categories stored in the database.

    Args:
        only_operating: When **True**, restrict the output to categories that
            are marked as operating expenses (``is_operating = 1``).  When
            **False** (default), all categories are returned.

    Returns:
        Alphabetically-sorted list of category names.
    """

    return list_expense_categories(only_operating=only_operating)


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401 – simple proxy
    """Translate a human-readable category name into its numeric identifier.

    Args:
        category_name: Name of the expense category, e.g. ``"rent"``.

    Returns:
        Integer primary-key value from the ``expense_categories`` table that
        represents *category_name*.
    """

    return get_category_id(category_name)


@_make_tool
def get_available_years_for_category_tool(category_id: int) -> List[int]:
    """List fiscal years for which yearly data exists for *category_id*.

    Args:
        category_id: Numeric identifier obtained from
            :pyfunc:`get_category_id_tool`.

    Returns:
        List of four-digit fiscal years in ascending order.
    """

    return get_available_years_for_category(category_id)


@_make_tool
def get_yearly_expense_tool(category_id: int, year: int) -> float:
    """Return the yearly expense (in millions USD) for the given parameters.

    Args:
        category_id: Identifier of the expense category.
        year: Four-digit fiscal year, e.g. ``2011``.

    Returns:
        Expense amount expressed in **millions** of USD.
    """

    return get_yearly_expense(category_id, year)


@_make_tool
def compute_percentage_change_tool(old_amount: float, new_amount: float) -> float:
    """Compute the percentage change from *old_amount* to *new_amount*.

    Args:
        old_amount: Baseline value.
        new_amount: Value after the change.

    Returns:
        Percentage change computed as ``(new_amount − old_amount) / old_amount × 100``.
    """

    return compute_percentage_change(old_amount, new_amount)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string rounded to *decimals* decimal places.

    Args:
        value: Raw float that represents a percentage (e.g. ``25.3521``).
        decimals: Number of decimal places to include (default **1**).

    Returns:
        Human-readable string such as ``"25.4%"``.
    """

    return format_as_percentage(value, decimals=decimals)


# --------------------------  Supplementary / decoy tools  ------------------


@_make_tool
def get_quarterly_expense_tool(category_name: str, year: int, quarter: int) -> float:
    """Return quarterly expense (in millions USD) for the specified parameters.

    Args:
        category_name: Name of the category, e.g. ``"rent"``.
        year: Four-digit fiscal year.
        quarter: Quarter number (**1** through **4**).

    Returns:
        Expense amount in millions USD for the requested quarter.
    """

    return get_quarterly_expense(category_name, year, quarter)


@_make_tool
def get_total_lease_payment_tool(year: int) -> int:
    """Return the scheduled lease payment (in thousands USD) for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Integer amount denominated in **thousands** of USD.
    """

    return get_total_lease_payment(year)


# ---------------------------------------------------------------------------
# Public list of tools – imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_expense_categories_tool,
    get_category_id_tool,
    get_available_years_for_category_tool,
    get_yearly_expense_tool,
    compute_percentage_change_tool,
    format_as_percentage_tool,
    # Supplementary / decoy tools
    get_quarterly_expense_tool,
    get_total_lease_payment_tool,
]
