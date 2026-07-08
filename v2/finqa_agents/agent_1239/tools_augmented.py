"""tools_augmented.py

Extended toolset backed by the *augmented* synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

These tools are intentionally designed so that solving the target task
requires multiple hops (e.g. obtain an index id first, then query daily
values, then compute percentage change, then format the final answer).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent, but used by public wrappers)
# ---------------------------------------------------------------------------

def _get_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' was not found. Run the "
            "synthetic_db_generator_augmented.py script first."
        )
    return sqlite3.connect(str(DB_PATH))


def _query_single_value(query: str, params: tuple):
    """Execute *query* that should return exactly one row and one column."""
    with _get_conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No data found for parameters: %s" % (params,))
        return row[0]

# ---------------------------------------------------------------------------
# Public tools available to a language-model agent
# ---------------------------------------------------------------------------


def list_all_indices() -> List[str]:
    """Return a list with the names of **all** stock-market indices in the DB."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM index_metadata ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def search_indices(keyword: str) -> List[str]:
    """
    Search for indices whose name contains *keyword* (case-insensitive).

    Example:
        >>> search_indices("S&P")
        ["s&p 500 index"]
    """
    pattern = f"%{keyword.lower()}%"
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT name FROM index_metadata WHERE lower(name) LIKE ? ORDER BY name",
            (pattern,),
        )
        return [row[0] for row in cur.fetchall()]


def get_index_id(index_name: str) -> int:
    """
    Obtain the internal *index_id* (integer) for a given index *name*.

    Many other tools operate with the integer ID rather than the textual name,
    so an agent often needs to call this helper first.
    """
    return int(
        _query_single_value(
            "SELECT index_id FROM index_metadata WHERE lower(name) = lower(?)",
            (index_name,),
        )
    )


def get_index_cumulative_value_by_id(index_id: int, date_iso: str) -> float:
    """
    Fetch the cumulative value for an index represented by *index_id* on
    *date_iso* (YYYY-MM-DD).

    Args:
        index_id: The numeric identifier obtained via `get_index_id`.
        date_iso: Specific date string.
    Returns:
        Floating-point cumulative value (e.g. 108.09).
    """
    return float(
        _query_single_value(
            """
            SELECT cumulative_value
            FROM index_daily_values
            WHERE index_id = ? AND date = ?
            """,
            (index_id, date_iso),
        )
    )


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Generic percentage change helper (end / start − 1) * 100."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero.")
    return (end_value / start_value - 1.0) * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """
    Format *value* (e.g. 8.094) into a human-readable percentage string with a
    percent sign, rounded to *decimals* places.

    Example:
        >>> format_as_percentage(8.094)
        '8.1%'
    """
    format_spec = f".{decimals}f"
    return f"{format(value, format_spec)}%"

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (non-essential for the target answer)
# ---------------------------------------------------------------------------


def get_random_market_quote(index_name: str) -> float:
    """Return a meaningless random float to potentially distract a naïve agent."""
    import random

    return round(random.uniform(80, 220), 2)
