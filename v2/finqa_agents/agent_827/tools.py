"""tools.py

This module exposes a minimal yet sufficient set of high-level tools that an agent can
use to answer questions about the synthetic financial scenario.  Direct SQL access is
NOT provided; instead, every tool encapsulates a well-defined piece of business
logic to force the agent to compose several calls (multi-hop reasoning) in order to
arrive at the final answer.
"""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")  # Default location used by the generator.


def _query_single_value(sql: str, params: tuple) -> Union[int, float]:
    """Run a SQL query that is expected to return exactly one numeric value."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"The database file '{_DB_PATH}' was not found. Have you run the "
            "synthetic_db_generator.py script?"
        )

    with sqlite3.connect(str(_DB_PATH)) as conn:
        cursor = conn.execute(sql, params)
        row = cursor.fetchone()
        if row is None:
            raise ValueError("No data returned from database for params=" + str(params))
        return row[0]


# ---------------------------------------------------------------------------
# Public tools – these functions are what the agent sees and can call.
# ---------------------------------------------------------------------------

def get_company_revenue(year: int) -> float:
    """Return Aon's total revenue (in millions USD) for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year for which revenue should be retrieved (e.g., 2011).

    Returns
    -------
    float
        The revenue figure for the given year.
    """
    sql = "SELECT revenue FROM company_financials WHERE year = ?;"
    return float(_query_single_value(sql, (year,)))


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    The formula used is:  (new - old) / old * 100
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100.0


def round_to_whole_percent(value: float) -> str:
    """Round *value* to the nearest whole number and append a percent sign.

    Example
    -------
    >>> round_to_whole_percent(112.7)
    '113%'
    """
    return f"{int(round(value))}%"