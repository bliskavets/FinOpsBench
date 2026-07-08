"""tools.py

Human-readable utility layer that hides the raw SQLite database from the agent.
Every function declared here can be used as a standalone tool by an agentic
model.  The database file is expected to live in the current working
directory under the default name ``synthetic_finance.db`` (the same name that
synthetic_db_generator.py produces).  All monetary amounts are stored and
returned in USD millions as ``float`` values.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Low-level helpers (kept private – *not* exposed as tools).
###############################################################################

def _query_single(metric: str, year: int) -> float:
    """Internal helper that retrieves a single amount from the DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db file is missing. Run the database "
            "generator before using the tools."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM   reserve_amounts
            WHERE  LOWER(metric) = LOWER(?)
              AND  year = ?
            LIMIT 1;
            """,
            (metric, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for metric='{metric}' and year={year}."
            )
        return float(row[0])

###############################################################################
# Public tool functions (these are the only entry points visible to an agent).
###############################################################################

def list_available_metrics() -> List[str]:
    """Return all distinct reserve metrics stored in the database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db file is missing. Run the database "
            "generator before using the tools."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute("SELECT DISTINCT metric FROM reserve_amounts ORDER BY metric;")
        return [row[0] for row in cur.fetchall()]


def get_reserve_amount(metric: str, year: int) -> float:
    """Retrieve the amount (in USD millions) for a given reserve *metric* and *year*.

    Example:
        >>> get_reserve_amount("incurred but not reported reserves", 2011)
        210.9
    """
    return _query_single(metric, year)


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return *part* expressed as a percentage of *whole*.

    Args:
        part:      Numerator value.
        whole:     Denominator value.  Must be non-zero.
        decimals:  Number of decimal places to round to (default 1).

    Returns:
        A string like "43.9%".
    """
    if whole == 0:
        raise ZeroDivisionError("Denominator 'whole' must be non-zero.")
    pct = round(part / whole * 100, decimals)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)
