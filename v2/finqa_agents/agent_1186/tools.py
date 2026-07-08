#!/usr/bin/env python3
"""
Tools for interacting with the (initial) synthetic finance database.
Each tool is a thin, human-readable abstraction that hides direct SQL and
exposes domain concepts instead.  The agent (or the reference plan) is
expected to compose several tools to reach the final answer.
"""
import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Low-level helper (private)
# ---------------------------------------------------------------------------
_DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Union[str, Path] = _DB_FILENAME):
    """Return a fresh sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(str(db_path))


# ---------------------------------------------------------------------------
# Public tools (to be registered with an agent)
# ---------------------------------------------------------------------------

def get_unrecognized_tax_benefit_balance(year: int) -> float:
    """Return the year-end balance (in millions USD) of unrecognised tax benefits.

    Parameters
    ----------
    year : int
        Calendar year for which the balance is requested (e.g. 2009).

    Returns
    -------
    float
        Balance at 31-Dec of the specified year in millions USD.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_million_usd
              FROM unrecognized_tax_benefits
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No tax-benefit balance stored for year {year}")
        return float(row[0])


def compute_percentage_change(previous_value: float, current_value: float) -> float:
    """Compute percentage change from *previous_value* to *current_value*.

    The formula used is (current − previous) / previous * 100.

    Returns
    -------
    float
        Signed percentage change (negative indicates a decrease).
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value must be non-zero to compute percentage change")
    return (current_value - previous_value) / previous_value * 100.0


def format_as_percent(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with given decimal precision.

    Examples
    --------
    >>> format_as_percent(-10.5)
    '-10.5%'
    """
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)
