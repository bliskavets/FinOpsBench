import sqlite3
from pathlib import Path
from typing import List

"""
This file exposes a minimal set of high-level helper functions – “tools” – that an
agent can call to eventually solve the question: “What is the working capital
turnover in 2015?”

Design principles
-----------------
1.  No raw SQL is ever exposed.  Each tool performs exactly **one** small logical
    operation so that answering the question requires several tool invocations
    (multi-hop reasoning).
2.  Each tool has a clear, human-readable name and a concise docstring that
    describes *only* what the tool does – it never hints at how or when the
    agent should use it.
3.  Values are returned as Python primitives (int or float).  Formatting the
    final answer as a string is left to the agent / the correct plan code.

All numbers are stored and returned in **millions of U.S. dollars** unless
otherwise specified.
"""

DB_PATH = Path("synthetic_finance.db").resolve()


def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # SQLite URI for read-only.  This prevents an agent from writing anything.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#   Finance data retrieval tools
# ---------------------------------------------------------------------------

def get_revenue(year: int) -> int:
    """Return the revenue for the specified year (in millions USD)."""
    query = "SELECT revenue FROM income_statement WHERE year = ?"
    with _get_connection() as con:
        row = con.execute(query, (year,)).fetchone()
    if row is None or row[0] is None:
        raise ValueError(f"Revenue for year {year} not found.")
    return int(row[0])


def get_working_capital(year: int) -> int:
    """Return the working capital for the specified year (in millions USD)."""
    query = "SELECT working_capital FROM balance_sheet WHERE year = ?"
    with _get_connection() as con:
        row = con.execute(query, (year,)).fetchone()
    if row is None or row[0] is None:
        raise ValueError(f"Working capital for year {year} not found.")
    return int(row[0])


# ---------------------------------------------------------------------------
#   Generic math helper tools (keep the path multi-hop)
# ---------------------------------------------------------------------------

def average(values: List[float]) -> float:
    """Return the arithmetic mean of the supplied numeric values."""
    if not values:
        raise ValueError("The values list must not be empty.")
    return sum(values) / len(values)


def ratio(numerator: float, denominator: float) -> float:
    """Return numerator divided by denominator with full precision."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero.")
    return numerator / denominator


def round_to_one_decimal(value: float) -> float:
    """Round *value* to one decimal place (e.g., 8.83 → 8.8)."""
    return round(value, 1)
