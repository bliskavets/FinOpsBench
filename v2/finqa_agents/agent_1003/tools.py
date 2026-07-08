"""tools.py

This module defines the public tool functions that an autonomous agent is allowed to
invoke while reasoning about the scenario.  Each tool is a **pure** function: it
receives normal Python arguments, fetches the relevant data hidden inside the
SQLite database created by *synthetic_db_generator.py*, performs a very small
unit of work and returns a Python value ( primitives only – no DB cursors ).

For the initial version of the environment the agent will have to

    1. Retrieve the total aggregate debt of the company’s unconsolidated JV’s
       for a specific statement date.
    2. Retrieve the company’s proportionate share of that debt for the same
       date.
    3. Perform the required arithmetic on its own to obtain the percentage.

The tools deliberately keep the pieces of information separate so that the agent
has to perform at least one reasoning hop ( share / total * 100 ).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, Union

# Path to the SQLite database.  The generator script always writes to this file
# unless the harness overrides it.  We resolve it relative to the current file
# so that importing still works when CWD is different.
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers – *not* exposed to the agent directly                     #
###############################################################################

def _fetch_single_value(query: str, params: tuple[Union[str, int, float], ...]) -> Optional[float]:
    """Run a SELECT that is expected to return exactly one row with one column.

    Returns None if the query returns zero rows; raises ValueError if it returns
    more than one row.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"The synthetic DB was not found at '{_DB_PATH}'. Have you run the "
            "database generator first?"
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()

    if len(rows) == 0:
        return None
    if len(rows) > 1:
        raise ValueError("Query returned more than one row, expected exactly one.")
    return float(rows[0][0])

###############################################################################
# Public tools                                                               #
###############################################################################

def get_total_unconsolidated_jv_debt(statement_date: str) -> Optional[float]:
    """Return the *total* aggregate debt (in billions of USD) of all the company’s
    unconsolidated real-estate joint ventures for a given statement date.

    Example:
        >>> get_total_unconsolidated_jv_debt("2014-12-31")
        4.6
    """
    query = (
        "SELECT total_debt_billion FROM unconsolidated_jv_debt "
        "WHERE statement_date = ?"
    )
    return _fetch_single_value(query, (statement_date,))


def get_company_share_unconsolidated_jv_debt(statement_date: str) -> Optional[float]:
    """Return the company’s proportionate share (in billions of USD) of the debt
    of its unconsolidated real-estate joint ventures for the given date.

    Example:
        >>> get_company_share_unconsolidated_jv_debt("2014-12-31")
        1.8
    """
    query = (
        "SELECT company_share_billion FROM unconsolidated_jv_debt "
        "WHERE statement_date = ?"
    )
    return _fetch_single_value(query, (statement_date,))

# Optional convenience tool – not strictly necessary but provided for agents
# that struggle with basic arithmetic.

def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return `numerator / denominator * 100` formatted as a string with the given
    number of decimal places followed by a percent sign.

    The function does *no* validation other than protecting against division by
    zero.  If `denominator` is 0, a ZeroDivisionError is raised.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = round(numerator / denominator * 100, decimals)
    # Use the standard representation used in the dataset, e.g. "39.1%"
    return f"{pct}%"


__all__ = [
    "get_total_unconsolidated_jv_debt",
    "get_company_share_unconsolidated_jv_debt",
    "calculate_percentage",
]