"""tools.py

A small collection of helper functions ("tools") that an agent can call to
retrieve information from the synthetic finance database and to perform common
financial calculations.  Each function is intentionally limited in scope so an
agent must combine them in multiple steps to arrive at the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _run_query(query: str, params: tuple) -> list[tuple]:
    """Execute a SQL query against the SQLite database and return all rows."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {_DB_PATH.resolve()}. Make sure "
            "to run `synthetic_db_generator.py` before using the tools."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools (these are the ONLY functions the agent is supposed to call)
# ---------------------------------------------------------------------------

def get_cumulative_value(company_name: str, year: int) -> Optional[float]:
    """Return the cumulative index value for *company_name* in *year*.

    Parameters
    ----------
    company_name : str
        Name of the company / index (case-insensitive).
    year : int
        Calendar year.

    Returns
    -------
    float | None
        The cumulative value (e.g., base-100 series). Returns *None* if the
        record does not exist.
    """
    query = (
        "SELECT index_value FROM stock_performance "
        "WHERE lower(company) = lower(?) AND year = ?;"
    )
    rows = _run_query(query, (company_name, year))
    return rows[0][0] if rows else None


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Compute the percentage change between *start_value* and *end_value*.

    The result is expressed as a plain percentage (not a fraction).  For
    example, 0.24 → 0.24%? No: 0.24 → 24.0.
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percentage change.")
    return (end_value - start_value) / start_value * 100.0


def format_as_percentage(value: float, decimals: int = 0) -> str:
    """Format *value* as a percentage string.

    By default the number is rounded to an integer percentage (e.g., 24%).  Use
    *decimals* to keep more precision (e.g., decimals=2 → 24.12%).
    """
    if decimals == 0:
        value = round(value)
        return f"{int(value)}%"
    else:
        return f"{value:.{decimals}f}%"