"""tool_proxy.py – bridges the *tools_augmented.py* helpers to
smolagents’ @_make_tool interface so that *agent_runner.py* can import a ready
list of tool objects (TOOLS).

The wrapper also makes sure the augmented SQLite database exists and is fully
populated *at import-time*, guaranteeing that every tool call can access the
required tables regardless of the order in which the user executes scripts.
"""
from __future__ import annotations

import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the augmented finance database is present & up-to-date.
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance_augmented.db"

try:
    from synthetic_db_generator_augmented import create_schema, populate_data
except ImportError as exc:  # pragma: no cover – must be present in environment
    raise ImportError(
        "synthetic_db_generator_augmented.py must be available so the tool "
        "proxy can prepare the SQLite database."
    ) from exc


def _ensure_augmented_db() -> None:
    """Create (or refresh) the augmented synthetic-finance SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# Run immediately so the DB exists before any tool call happens.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import domain helpers from *tools_augmented.py*.
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_alias_to_official,
    list_all_series,
    get_annual_return_for_official,
    calculate_difference_between_official,
    get_monthly_return_for_official,  # (noise / distraction tool)
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap every helper with smolagents’ @_make_tool decorator.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def resolve_alias_to_official_tool(alias_name: str) -> str:  # noqa: D401
    """Resolve an alias (e.g. "apple inc .", "aapl") to the canonical name.

    Args:
        alias_name: Case-insensitive alias of the equity/benchmark series.

    Returns:
        The *official* series name stored in the database (e.g. "Apple Inc.").
    """
    return resolve_alias_to_official(alias_name)


@_make_tool
def list_all_series_tool() -> List[str]:  # noqa: D401
    """Return all official series names known to the database.

    Args:
        None

    Returns:
        Alphabetically sorted list of canonical series names.
    """
    return list_all_series()


@_make_tool
def get_annual_return_for_official_tool(official_name: str, year: int) -> float:  # noqa: D401
    """Get a *yearly* cumulative total shareholder return (TSR) figure.

    Args:
        official_name: Canonical name obtained from
            ``resolve_alias_to_official_tool``.
        year: Fiscal year of interest, e.g. 2014.

    Returns:
        Cumulative TSR value indexed to $100 in 2013.
    """
    return get_annual_return_for_official(official_name, year)


@_make_tool
def calculate_difference_between_official_tool(
    first_official_name: str, second_official_name: str, year: int
) -> float:  # noqa: D401
    """Compute the performance gap: ``first – second`` for *year*.

    Args:
        first_official_name: Canonical name of the **minuend** series.
        second_official_name: Canonical name of the **subtrahend** series.
        year: Fiscal year to compare.

    Returns:
        Positive value ⇒ first out-performed second; negative ⇒ under-performed.
    """
    return calculate_difference_between_official(first_official_name, second_official_name, year)


@_make_tool
def get_monthly_return_for_official_tool(official_name: str, year: int, month: int) -> float:  # noqa: D401
    """Retrieve a *monthly* TSR data-point (mostly a distraction tool).

    Args:
        official_name: Canonical series name.
        year: Fiscal year, e.g. 2015.
        month: Calendar month (1-12).

    Returns:
        Cumulative TSR at the end of the specified month.
    """
    return get_monthly_return_for_official(official_name, year, month)


# ---------------------------------------------------------------------------
# 4️⃣  Export the list of tool objects expected by *agent_runner.py*.
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_alias_to_official_tool,
    list_all_series_tool,
    get_annual_return_for_official_tool,
    calculate_difference_between_official_tool,
    get_monthly_return_for_official_tool,  # included intentionally as noise
]
