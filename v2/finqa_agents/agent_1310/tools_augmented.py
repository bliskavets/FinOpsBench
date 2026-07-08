"""tools_augmented.py

A richer collection of tools that sit on top of the *augmented* synthetic
finance database generated via *synthetic_db_generator_augmented.py*.
The API purposely exposes only semantically-meaningful helper functions
instead of raw SQL access in order to force an agent to reason about how
individual pieces of information have to be combined.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:  # noqa: D401
    """Return a connection handle to the synthetic finance database."""
    return sqlite3.connect(db_path or DB_PATH)


# ---------------------------------------------------------------------------
# Public tools accessible to the agent
# ---------------------------------------------------------------------------

# ─────────────────────────────────────────────────────────────────────────────
# 1.  Low-level asbestos-case activity accessors
# ─────────────────────────────────────────────────────────────────────────────

def get_starting_asbestos_cases(year: int) -> int:
    """Return the number of asbestos cases pending *at the beginning* of *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT starting_cases FROM asbestos_case_activity WHERE year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No asbestos activity data found for year {year}.")
        return row[0]


def get_asbestos_adjustments(year: int) -> int:
    """Return bookkeeping adjustments (+/-) to asbestos cases recorded in *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT adjustments FROM asbestos_case_activity WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No asbestos activity data found for year {year}.")
        return row[0]


def get_asbestos_new_cases(year: int) -> int:
    """Return the count of *new* asbestos cases filed during *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT new_cases FROM asbestos_case_activity WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No asbestos activity data found for year {year}.")
        return row[0]


def get_asbestos_resolved_cases(year: int) -> int:
    """Return the number of asbestos cases *resolved* in *year* (always ≥ 0)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT resolved_cases FROM asbestos_case_activity WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No asbestos activity data found for year {year}.")
        return row[0]


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Mid-level helpers that compose the primitives above
# ─────────────────────────────────────────────────────────────────────────────

def calculate_pending_asbestos_cases(year: int) -> int:  # noqa: D401
    """Return the number of *pending* asbestos cases at year-end for *year*.

    Formula:
        pending = starting_cases + adjustments + new_cases − resolved_cases
    """
    start = get_starting_asbestos_cases(year)
    adj = get_asbestos_adjustments(year)
    new = get_asbestos_new_cases(year)
    resolved = get_asbestos_resolved_cases(year)
    return start + adj + new - resolved


def compare_pending_cases(year_a: int, year_b: int) -> int:
    """Return *pending_b − pending_a*, i.e. numeric change between two years."""
    pending_a = calculate_pending_asbestos_cases(year_a)
    pending_b = calculate_pending_asbestos_cases(year_b)
    return pending_b - pending_a


# ─────────────────────────────────────────────────────────────────────────────
# 3.  High-level utility helpers (generic)
# ─────────────────────────────────────────────────────────────────────────────

def compute_percentage_change(original_value: int | float, new_value: int | float, *, decimals: int = 1) -> str:
    """Return the percentage change from *original_value* → *new_value* as a string."""
    if original_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - original_value) / original_value * 100.0
    return f"{pct:.{decimals}f}%"


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Distraction / flavour tools (not required for the target question)
# ─────────────────────────────────────────────────────────────────────────────

def get_total_settlement_amount(category: str, *, start_year: Optional[int] = None, end_year: Optional[int] = None) -> float:
    """Return aggregate lawsuit settlements (in million USD) for *category*.

    Parameters
    ----------
    category
        Lawsuit category to filter for (e.g., "patent", "asbestos").
    start_year, end_year
        Inclusive year range filter; if omitted the whole table is used.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        query = "SELECT SUM(settlement) FROM lawsuits WHERE category = ?"
        params: List = [category]
        if start_year is not None:
            query += " AND year_filed >= ?"
            params.append(start_year)
        if end_year is not None:
            query += " AND year_filed <= ?"
            params.append(end_year)
        cur.execute(query + ";", tuple(params))
        value = cur.fetchone()[0]
        return value or 0.0


def get_economic_indicator(year: int, indicator: str) -> float:
    """Return the numeric *value* for a given economic *indicator* in *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM economic_indicators WHERE year = ? AND indicator = ?;
            """,
            (year, indicator),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No economic indicator '{indicator}' for year {year}.")
        return row[0]


# The list below can be imported elsewhere to register every public tool
# automatically (e.g. when wiring up a smol-agent).
__all__ = [
    # low-level asbestos
    "get_starting_asbestos_cases",
    "get_asbestos_adjustments",
    "get_asbestos_new_cases",
    "get_asbestos_resolved_cases",
    # mid-level
    "calculate_pending_asbestos_cases",
    "compare_pending_cases",
    # generic helper
    "compute_percentage_change",
    # distraction helpers
    "get_total_settlement_amount",
    "get_economic_indicator",
]