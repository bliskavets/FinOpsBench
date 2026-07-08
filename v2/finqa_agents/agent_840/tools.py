"""Tools for interacting with the synthetic_finance.db and performing basic
calculations needed to answer questions about the specific reserves that are
held in the Allowance for Loan and Lease Losses (ALLL).

Each tool is deliberately simple and human-readable so an LLM can decide which
one to call.  None of them expose raw SQL – they provide small, well-scoped
operations that together allow the agent to obtain the final answer in multiple
steps (multi-hop reasoning).

Database file expected:  synthetic_finance.db (created by synthetic_db_generator.py)
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Helper – internal only (NOT exposed as a tool)
###############################################################################

def _query_single_float(sql: str, params: tuple) -> float:
    """Execute SQL and return the first column of the first row as a float."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No result returned from the database for query.")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
# Public tools (these will be visible to the agent)
###############################################################################

def get_specific_reserve_billion(year: int) -> float:  # noqa: D401
    """Return the amount (in billions of USD) of specific reserves that were
    held in the ALLL for the total TDR portfolio in the given *year*.
    Example:  get_specific_reserve_billion(2014) -> 0.4
    """
    sql = "SELECT amount_billion FROM specific_reserves WHERE year = ?"
    return _query_single_float(sql, (year,))


def add_numbers(a: Union[int, float], b: Union[int, float]) -> float:  # noqa: D401
    """Return the arithmetic sum of two numbers a and b.
    This simple mathematical tool enables an agent to combine numeric values
    obtained from separate database queries.
    """
    return float(a) + float(b)


def format_billion_number(number: Union[int, float]) -> str:  # noqa: D401
    """Format a numeric *number* expressed in billions as a compact string that
    drops the leading zero when the value is less than one.

    For example:
        0.9  -> ".9"
        1.2  -> "1.2"

    The output mirrors the style used in the source document from which the
    task is derived, enabling the agent to present its answer in the expected
    form.
    """
    num_float = float(number)
    # Use standard string conversion first
    text = str(num_float).rstrip("0").rstrip(".")
    # Strip leading zero only if value < 1 (e.g., 0.9 -> .9)
    if num_float < 1 and text.startswith("0"):
        text = text[1:]
    return text
