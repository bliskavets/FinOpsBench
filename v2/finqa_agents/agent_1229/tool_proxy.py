from __future__ import annotations

"""tool_proxy.py – exposes the domain helpers as *smol-agents* tools
so that *agent_runner.py* can import a single ``TOOLS`` list and hand it to
`smolagents.ToolCallingAgent`.

Every public function from ``tools_augmented.py`` that the LLM might need is
wrapped with ``@smolagents.tools.tool`` to generate a *Tool* object whose
signature & docstring can be converted into an OpenAI function schema.

We also take care of (re-)creating the SQLite database on first use so that
running the agent from a clean directory works out-of-the-box.
"""

from typing import List, Optional
import os
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (raw, undecorated)
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db
from tools_augmented import (
    get_category_id,
    list_core_categories,
    get_track_miles,
    get_route_miles,
    get_distractor_categories,
    sum_miles_for_categories,
    compute_percentage,
    get_headquarters_employee_count,
    get_field_employee_count,
)

_DB_PATH: str = "synthetic_finance.db"  # expected path used by tools layer

# ---------------------------------------------------------------------------
# Internal safety net: make sure the DB exists **before** any tool call.
# ---------------------------------------------------------------------------

def _ensure_augmented_db(path: str = _DB_PATH) -> None:
    """Create the *augmented* SQLite database if it is missing or still in its
    legacy one-table format.  We test for the existence of the reference table
    ``categories`` which only exists in the new schema.
    """

    needs_regen = False

    if not os.path.exists(path):
        needs_regen = True
    else:
        try:
            conn = sqlite3.connect(path)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories';")
            row = cur.fetchone()
            conn.close()
            if row is None:
                needs_regen = True  # legacy schema detected
        except sqlite3.DatabaseError:
            # Corrupted or non-SQLite file – regenerate
            needs_regen = True

    if needs_regen:
        create_augmented_db(path)


# ---------------------------------------------------------------------------
# Wrappers – each one calls ``_ensure_augmented_db`` first and then delegates
# to the corresponding helper from *tools_augmented*.
# ---------------------------------------------------------------------------


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the numeric primary-key id that corresponds to *category_name*.

    Args:
        category_name: Human-readable category name (e.g. "route").

    Returns:
        Integer id inside the database.
    """
    _ensure_augmented_db()
    return get_category_id(category_name)


@_make_tool
def list_core_categories_tool() -> List[str]:
    """List the four *core* track-mile categories that sum to *total track miles*.

    Returns:
        List of category names ordered by their id.
    """
    _ensure_augmented_db()
    return list_core_categories()


@_make_tool
def get_track_miles_tool(year: int, category_id: int) -> int:
    """Return the mileage figure for a specific *(year, category_id)* pair.

    Args:
        year: Fiscal year (e.g. 2013).
        category_id: Numeric id as obtained from ``get_category_id_tool``.

    Returns:
        Miles reported for that combination.
    """
    _ensure_augmented_db()
    return get_track_miles(year, category_id)


@_make_tool
def get_route_miles_tool(year: int) -> int:
    """Shortcut: fetch the **route miles** for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Route-mile figure for the supplied year.
    """
    _ensure_augmented_db()
    return get_route_miles(year)


@_make_tool
def get_distractor_categories_tool() -> List[str]:
    """Return category names that are *not* part of the core set (irrelevant).

    Returns:
        List of non-core category names.
    """
    _ensure_augmented_db()
    return get_distractor_categories()


@_make_tool
def sum_miles_for_categories_tool(year: int, category_ids: List[int]) -> int:
    """Aggregate miles across several categories for a given *year*.

    Args:
        year:  Fiscal year.
        category_ids: List of category ids whose miles should be summed.

    Returns:
        Sum of miles for the specified year and categories.
    """
    _ensure_augmented_db()
    return sum_miles_for_categories(year, category_ids)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Return ``part / whole`` formatted as a percentage string.

    Args:
        part:     Numerator.
        whole:    Denominator (must be non-zero).
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage string (e.g. "62.6%").
    """
    # No DB involved, but call safeguard for consistency
    _ensure_augmented_db()
    return compute_percentage(part, whole, decimals)


# -------------------------- Distractor tools ------------------------------

@_make_tool
def get_headquarters_employee_count_tool(year: int) -> int:
    """Return the number of HQ employees for *year* (irrelevant to mileage).

    Args:
        year: Fiscal year.

    Returns:
        Employee head-count located at headquarters.
    """
    _ensure_augmented_db()
    return get_headquarters_employee_count(year)


@_make_tool
def get_field_employee_count_tool(year: int) -> int:
    """Return the number of *field* employees for *year* (also irrelevant).

    Args:
        year: Fiscal year.

    Returns:
        Employee count in the field.
    """
    _ensure_augmented_db()
    return get_field_employee_count(year)


# ---------------------------------------------------------------------------
# Public list that *agent_runner.py* will import.
# ---------------------------------------------------------------------------

TOOLS = [
    get_category_id_tool,
    list_core_categories_tool,
    get_track_miles_tool,
    get_route_miles_tool,
    get_distractor_categories_tool,
    sum_miles_for_categories_tool,
    compute_percentage_tool,
    get_headquarters_employee_count_tool,
    get_field_employee_count_tool,
]
