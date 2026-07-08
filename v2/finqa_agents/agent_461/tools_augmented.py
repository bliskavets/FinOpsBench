"""tools_augmented.py

High-level helper functions ("tools") that an agent can invoke while working
with the augmented synthetic finance database.  The raw schema is intentionally
split across several tables and peppered with decoy data.  These abstractions
shield the agent from SQL while *not* giving away the final answer in a single
call—multiple hops are necessary.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)                                
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_suffix("").parent / "synthetic_finance.db"


def _scalar(query: str, params: tuple = ()) -> float:
    """Execute *query* and return the first column of the first row as float."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s %s" % (query, params))
        return float(row[0])
    finally:
        conn.close()


def _column(query: str, params: tuple = ()) -> List:
    """Return the first column of every row for *query* as a Python list."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools                                                               
# ---------------------------------------------------------------------------

# ---- Discovery helpers ----------------------------------------------------

def list_funded_years() -> List[int]:
    """Return all years that have *funded*‐plan contribution entries."""
    return list(map(int, _column("SELECT year FROM funded_contributions ORDER BY year;")))


def list_unfunded_years() -> List[int]:
    """Return all years that have *unfunded*‐plan payment entries."""
    return list(map(int, _column("SELECT year FROM unfunded_payments ORDER BY year;")))


def list_misc_flow_types() -> List[str]:
    """Return the cash-flow types tracked in the misc_cash_flows table (decoy)."""
    return _column("SELECT DISTINCT flow_type FROM misc_cash_flows ORDER BY flow_type;")

# ---- Data-access helpers ---------------------------------------------------

def get_funded_contribution(year: int) -> float:
    """Return the cash contributions *to funded plans* for the specified *year* (USD millions)."""
    return _scalar("SELECT amount FROM funded_contributions WHERE year = ?;", (year,))


def get_unfunded_payment(year: int) -> float:
    """Return the benefit payments *for unfunded plans* for the specified *year* (USD millions)."""
    return _scalar("SELECT amount FROM unfunded_payments WHERE year = ?;", (year,))


def get_misc_cash_flow(year: int, flow_type: str) -> float:
    """Return the amount associated with *flow_type* in *year* from the decoy table.
    This tool is irrelevant to the pension-funding question and exists only as a
    potential distraction.
    """
    return _scalar(
        "SELECT amount FROM misc_cash_flows WHERE year = ? AND flow_type = ?;",
        (year, flow_type),
    )

# ---- Arithmetic helpers ----------------------------------------------------

def add(a: float, b: float) -> float:
    """Return the sum of *a* and *b*.  Provided so the agent can build totals."""
    return a + b


def percentage_increase(new_value: float, old_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*, rounded to 2 decimal places."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage increase from a zero base value.")
    return round(((new_value - old_value) / old_value) * 100.0, 2)
