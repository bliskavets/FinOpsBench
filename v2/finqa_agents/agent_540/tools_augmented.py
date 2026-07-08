"""tools_augmented.py
--------------------------------------------------
A richer set of abstractions ("tools") built on top of the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Each function is deliberately limited in scope so that an agent has to compose
multiple tools – potentially across several hops – to arrive at the final
answer.  Doc-strings are *extremely* explicit so that a language-model agent can
infer the purpose of each tool without inspecting the implementation.
--------------------------------------------------
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# INTERNAL CONSTANTS & HELPERS
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # populated by the augmented DB generator


def _connect(db_path: str = _DB_PATH) -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* connection to the SQLite database."""
    # `uri=True` + `mode=ro` prevents write-operations from tool usage.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# LOW-LEVEL RETRIEVAL TOOLS (IDs, ENUMERATIONS)
# ---------------------------------------------------------------------------

def get_all_fiscal_years() -> List[int]:
    """Return a list of fiscal years available in the database.

    Example
    -------
    >>> get_all_fiscal_years()
    [2001, 2002, 2003, 2004, 2005]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM fiscal_years ORDER BY year ASC")
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def find_fiscal_year_id(year: int) -> Optional[int]:
    """Map a *calendar year* to its internal primary-key identifier.

    Returns `None` if the year does not exist in the DB.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,))
        row = cur.fetchone()
    return None if row is None else int(row[0])


def list_financial_metrics() -> List[str]:
    """Return every recognised financial metric (e.g., *net sales*, *net income*)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM financial_metrics ORDER BY metric_name ASC")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def find_metric_id(metric_name: str) -> Optional[int]:
    """Resolve a metric name (case-insensitive) to its internal identifier."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM financial_metrics
            WHERE LOWER(metric_name) = LOWER(?)
            """,
            (metric_name,),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])


# ---------------------------------------------------------------------------
# MID-LEVEL FACT RETRIEVAL TOOLS
# ---------------------------------------------------------------------------

def get_metric_value(fiscal_year_id: int, metric_id: int) -> Optional[float]:
    """Retrieve a *single numeric value* from the fact table using surrogate IDs.

    Parameters
    ----------
    fiscal_year_id : int
        The surrogate‐key ID from the *fiscal_years* table.
    metric_id : int
        The surrogate‐key ID from the *financial_metrics* table.

    Returns
    -------
    Optional[float]
        The requested value (in millions) or `None` if the combination is
        missing.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM income_statement_values
            WHERE fiscal_year_id = ? AND metric_id = ?
            """,
            (fiscal_year_id, metric_id),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# NUMERICAL / ANALYTICS UTILITIES (RE-USED ACROSS MULTIPLE QUESTIONS)
# ---------------------------------------------------------------------------

def calculate_percentage_change(base_value: float, new_value: float) -> float:
    """Generic utility to compute the *percentage* change from *base* to *new*.

    Formula::

        ((new_value - base_value) / base_value) * 100

    This tool purposely performs **no rounding** so that callers can format the
    result as they desire.
    """
    if base_value == 0:
        raise ZeroDivisionError("base_value cannot be zero when computing percentage change.")
    return ((new_value - base_value) / base_value) * 100.0


def pretty_format_percentage(value: float, decimals: int = 0) -> str:
    """Convert a raw numeric percentage into a human-friendly string.

    Examples
    --------
    >>> pretty_format_percentage(8.7)
    '9%'
    >>> pretty_format_percentage(8.742, decimals=2)
    '8.74%'
    """
    rounded = round(value, decimals)
    if rounded == -0.0:
        rounded = 0.0
    if decimals == 0:
        return f"{int(rounded)}%"
    formatted = (f"{rounded:.{decimals}f}").rstrip("0").rstrip(".")
    return f"{formatted}%"


# ---------------------------------------------------------------------------
# DISTRACTION / OPTIONAL TOOLS (NOT NEEDED FOR THE CORRECT ANSWER)
# ---------------------------------------------------------------------------

_SEGMENT_CACHE: Optional[List[str]] = None  # simple in-memory cache


def list_business_segments() -> List[str]:
    """Return the list of corporate segments (noise for agents)."""
    global _SEGMENT_CACHE
    if _SEGMENT_CACHE is not None:
        return _SEGMENT_CACHE
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name ASC")
        rows = cur.fetchall()
    _SEGMENT_CACHE = [r[0] for r in rows]
    return _SEGMENT_CACHE


def get_segment_sales(segment_name: str, year: int) -> Optional[float]:
    """Retrieve sales for a *single* segment and year (added complexity)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ss.sales_value
            FROM segment_sales AS ss
            JOIN segments       AS s  ON s.id  = ss.segment_id
            JOIN fiscal_years   AS fy ON fy.id = ss.fiscal_year_id
            WHERE LOWER(s.name) = LOWER(?) AND fy.year = ?
            """,
            (segment_name, year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_total_segment_sales(year: int) -> float:
    """Sum the sales of *all* segments for a given year (additional noise)."""
    total = 0.0
    for seg in list_business_segments():
        val = get_segment_sales(seg, year)
        if val is not None:
            total += val
    return total


def calculate_absolute_change(base_value: float, new_value: float) -> float:
    """Compute the *absolute* difference between two values (distractor)."""
    return new_value - base_value


def calculate_cagr(start_value: float, end_value: float, num_years: int) -> float:
    """Compute a Compound Annual Growth Rate (another distractor)."""
    if start_value <= 0:
        raise ValueError("start_value must be positive for CAGR calculation")
    return ((end_value / start_value) ** (1 / num_years) - 1) * 100


# ---------------------------------------------------------------------------
# UTILITY FOR AGENTS TO QUICKLY COMBINE LOOK-UP + VALUE (OPTIONAL)
# ---------------------------------------------------------------------------

def get_metric_value_by_name(year: int, metric_name: str) -> Optional[float]:
    """Slightly higher-level helper: *one step* wrapper around two look-ups.

    Although this shortcut exists, an agent *could* still opt for the
    find-ID + fetch-value path (hence the environment allows multiple routes).
    """
    fy_id = find_fiscal_year_id(year)
    m_id = find_metric_id(metric_name)
    if fy_id is None or m_id is None:
        return None
    return get_metric_value(fy_id, m_id)


# Default export list (mostly for linting / import-star safety)
__all__ = [
    # basic enumeration / mapping tools
    "get_all_fiscal_years",
    "find_fiscal_year_id",
    "list_financial_metrics",
    "find_metric_id",
    "get_metric_value",
    # analytical utilities
    "calculate_percentage_change",
    "pretty_format_percentage",
    # distraction tools
    "list_business_segments",
    "get_segment_sales",
    "get_total_segment_sales",
    "calculate_absolute_change",
    "calculate_cagr",
    # optional convenience
    "get_metric_value_by_name",
]