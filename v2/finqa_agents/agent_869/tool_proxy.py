from __future__ import annotations

"""tool_proxy.py
=================
Expose the finance-domain helpers contained in ``tools_augmented.py`` as
proper *smolagents* Tool objects so that they can be consumed by
``agent_runner.py``.

Important requirements:
1.  Every wrapped function **must** have a docstring that the
    *smolagents* JSON-schema generator can successfully parse.  That
    means each argument has to be explicitly documented under an "Args:"
    section (Google-style) or with ``:param`` (Sphinx-style).  Omitting
    an argument description leads to a ``DocstringParsingException``.
2.  ``tools_augmented`` ships with a faulty ``_with_conn`` helper that
    is **not** a real context manager.  We patch it at import time – the
    same fix used in ``correct_plan_augmented.py`` – *before* any of the
    public helpers are called.
3.  ``agent_runner.py`` expects this module to expose a **global** list
    called ``TOOLS`` containing the wrapped Tool objects.
"""

###############################################################################
# Standard library imports
###############################################################################
from contextlib import contextmanager
from typing import List
import sqlite3

###############################################################################
# Third-party import – smolagents
###############################################################################
try:
    from smolagents.tools import tool as _make_tool  # decorator that turns a fn into a Tool
    from smolagents import Tool  # only for typing / for the final TOOLS list
except ImportError as exc:  # pragma: no cover – installed in the evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific imports – patch & re-export
###############################################################################
import tools_augmented as ta  # noqa: E402  pylint: disable=wrong-import-position

# ---------------------------------------------------------------------------
# 1️⃣  Patch the broken internal context-manager in tools_augmented
# ---------------------------------------------------------------------------

@contextmanager  # type: ignore[misc]
def _with_conn_fixed():
    """Drop-in replacement for ``tools_augmented._with_conn``.

    It opens a SQLite connection *with* foreign-key enforcement, yields a
    cursor, then commits and closes the connection on exit.
    """

    conn = sqlite3.connect(ta.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    try:
        yield cur
    finally:
        conn.commit()
        conn.close()

# Apply the monkey-patch **before** any tool uses it.
ta._with_conn = _with_conn_fixed  # type: ignore[attr-defined]

###############################################################################
# 2️⃣  Convenience aliases to the real business-logic functions
###############################################################################
list_available_categories = ta.list_available_categories
find_category_id = ta.find_category_id
get_annual_surplus = ta.get_annual_surplus
get_total_surplus_for_year = ta.get_total_surplus_for_year
compute_percentage = ta.compute_percentage
get_quarterly_surplus = ta.get_quarterly_surplus  # deliberate red-herring

###############################################################################
# 3️⃣  Wrap each helper with @_make_tool and **fully documented** docstrings
###############################################################################

@_make_tool
def list_available_categories_tool() -> List[tuple]:
    """Return every (category_id, category_name) pair stored in the database.

    Args:
        None

    Returns:
        A list of tuples where each tuple is ``(category_id, category_name)``.
    """
    return list_available_categories()


@_make_tool
def find_category_id_tool(name_keyword: str) -> int:
    """Resolve the *unique* numeric identifier of a category.

    Args:
        name_keyword: Case-insensitive substring that must appear in the
            category name – e.g. "property and casualty".

    Returns:
        The integer ``category_id`` corresponding to the matching category.
    """
    return find_category_id(name_keyword)


@_make_tool
def get_annual_surplus_tool(year: int, category_id: int) -> float:
    """Fetch the statutory *annual* surplus for a single category.

    Args:
        year: Calendar year of interest (e.g. ``2014``).
        category_id: Numeric identifier returned by
            ``find_category_id_tool``.

    Returns:
        The statutory surplus expressed in **millions of USD**.
    """
    return get_annual_surplus(year, category_id)


@_make_tool
def get_total_surplus_for_year_tool(year: int) -> float:
    """Fetch the company-wide *total* statutory surplus for a given year.

    Args:
        year: Calendar year for which the consolidated total is required.

    Returns:
        Total statutory surplus for the company in that year (millions USD).
    """
    return get_total_surplus_for_year(year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 1) -> str:
    """Convert a ratio into a formatted percentage string.

    Args:
        numerator: The part value (e.g. surplus for a business line).
        denominator: The whole value (e.g. consolidated surplus). Must not be zero.
        precision: Number of digits after the decimal point to include in
            the output string.  The default ``1`` matches the company’s
            disclosure style.

    Returns:
        A string such as ``"53.0%"`` representing ``numerator / denominator``.
    """
    return compute_percentage(numerator, denominator, precision)


# ─────────────────────────────── Distractor tool ──────────────────────────────
@_make_tool
def get_quarterly_surplus_tool(year: int, quarter: int, category_id: int) -> float:
    """Return the statutory surplus for a *single quarter* (usually unnecessary).

    Args:
        year: Calendar year (e.g. 2014).
        quarter: Quarter number in the range 1 – 4.
        category_id: Numeric identifier of the category.

    Returns:
        Surplus for that specific quarter in millions of USD.
    """
    return get_quarterly_surplus(year, quarter, category_id)

###############################################################################
# 4️⃣  Public list consumed by agent_runner.py
###############################################################################

TOOLS: List[Tool] = [
    list_available_categories_tool,
    find_category_id_tool,
    get_annual_surplus_tool,
    get_total_surplus_for_year_tool,
    compute_percentage_tool,
    get_quarterly_surplus_tool,  # decoy – included for completeness
]
