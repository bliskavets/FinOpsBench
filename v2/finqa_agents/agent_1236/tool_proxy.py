from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *thin shim* that exposes the helper functions defined in
``tools_augmented.py`` as tools compatible with the **smolagents** library.
Each wrapper function is decorated with ``@_make_tool`` and strictly mirrors
its underlying implementation – we only enrich the docstrings so that
*smolagents* can generate a JSON schema for every parameter.
"""

from typing import List, Optional  # only for type-hints in docstrings
import os

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists before any tool is invoked (idempotent)
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_db  # noqa: E402

_DB_PATH = "synthetic_finance.db"
if not os.path.exists(_DB_PATH):
    build_db(_DB_PATH)

# ---------------------------------------------------------------------------
# Import the *real* business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_available_categories,
    list_years_for_category,
    get_annual_amount,
    safe_get_annual_amount,
    get_yoy_change,
    subtract,
    add,
    get_operating_cashflow,
    get_financing_cashflow,
)

# ---------------------------------------------------------------------------
# Wrapper functions – each with a fully-specified Google-style docstring
# ---------------------------------------------------------------------------


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return a list with every cash-flow category present in the database.

    Args:
        None
    Returns:
        A list of category names sorted alphabetically (e.g. ``["financing", "investing", "operating"]``).
    """

    return list_available_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List fiscal years recorded for the specified category.

    Args:
        category_name: The cash-flow category to inspect (e.g. ``"investing"``).
    Returns:
        A sorted list of integer years for which an *annual_amounts* row exists.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_annual_amount_tool(category_name: str, year: int) -> float:
    """Fetch the amount (in millions of USD) for a given *(category, year)*.

    Args:
        category_name: Cash-flow category (e.g. ``"investing"``).
        year: Fiscal year to query (e.g. ``2011``).
    Returns:
        The amount expressed in millions (positive for inflow, negative for outflow).
    Raises:
        ValueError: If the *(category, year)* row does not exist in the database.
    """

    return get_annual_amount(category_name, year)


@_make_tool
def safe_get_annual_amount_tool(category_name: str, year: int) -> Optional[float]:
    """Safe variant of :pyfunc:`get_annual_amount_tool`.

    Args:
        category_name: Cash-flow category name.
        year: Fiscal year to check.
    Returns:
        The amount in millions if present; ``None`` when the entry is missing.
    """

    return safe_get_annual_amount(category_name, year)


@_make_tool
def get_yoy_change_tool(category_name: str, year_from: int, year_to: int) -> float:
    """Return the year-over-year change for consecutive fiscal years.

    Args:
        category_name: Cash-flow category (e.g. ``"investing"``).
        year_from: The *earlier* year in the pair (e.g. ``2010``).
        year_to:   The *later*  year; must equal ``year_from + 1`` (e.g. ``2011``).
    Returns:
        The change in millions (positive number means an *increase*).
    """

    return get_yoy_change(category_name, year_from, year_to)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Arithmetic helper that returns ``a - b``.

    Args:
        a: Minuend.
        b: Subtrahend.
    Returns:
        The numeric result of the subtraction.
    """

    return subtract(a, b)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Arithmetic helper that returns ``a + b``.

    Args:
        a: First operand.
        b: Second operand.
    Returns:
        Sum of the two operands.
    """

    return add(a, b)


# ------------------------- Distractor helpers ------------------------------

@_make_tool
def get_operating_cashflow_tool(year: int) -> float:
    """Return synthetic operating cash-flow for the given year (distractor).

    Args:
        year: Fiscal year (e.g. ``2012``).
    Returns:
        Operating cash-flow in millions of USD.
    """

    return get_operating_cashflow(year)


@_make_tool
def get_financing_cashflow_tool(year: int) -> float:
    """Return synthetic financing cash-flow for the given year (distractor).

    Args:
        year: Fiscal year.
    Returns:
        Financing cash-flow in millions of USD.
    """

    return get_financing_cashflow(year)


# ---------------------------------------------------------------------------
# List of tool callables imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_categories_tool,
    list_years_for_category_tool,
    get_annual_amount_tool,
    safe_get_annual_amount_tool,
    get_yoy_change_tool,
    subtract_tool,
    add_tool,
    get_operating_cashflow_tool,
    get_financing_cashflow_tool,
]