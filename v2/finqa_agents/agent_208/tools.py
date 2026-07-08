"""tools.py

A collection of callable tools that an autonomous agent can use to answer
questions about expected benefit payments.  Each tool is a plain Python
function with a descriptive name and docstring.  The tools deliberately expose
only high-level operations – no raw SQL access – so that the agent must chain
several of them to reach the final answer.

All amounts are expressed in thousands of dollars.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal only (not exported as a tool)
# ---------------------------------------------------------------------------

def _open_conn():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database {_DB_PATH} not found. Make sure synthetic_db_generator.py "
            f"has been executed first."
        )
    conn = sqlite3.connect(str(_DB_PATH))
    return conn

# ---------------------------------------------------------------------------
# TOOLS – every public function is intended to be callable by an agent
# ---------------------------------------------------------------------------

def get_benefit_payment_for_year(year: int) -> Optional[int]:
    """Return the expected benefit payment for *year* (in thousands of dollars).

    If the year is not present in the statutory table, ``None`` is returned.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousands
              FROM benefit_payments
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_year_range(start_year: int, end_year: int) -> List[int]:
    """Return a Python list of years between *start_year* and *end_year* (inclusive)."""
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    return list(range(start_year, end_year + 1))


def calculate_total(amounts: List[int]) -> int:
    """Return the arithmetic sum of the *amounts* list."""
    return sum(amounts)


# A small registry which some agent frameworks may look for
TOOLS = [
    get_benefit_payment_for_year,
    get_year_range,
    calculate_total,
]

__all__ = [t.__name__ for t in TOOLS]