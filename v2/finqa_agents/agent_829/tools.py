"""tools.py

This module exposes a *small* set of high-level helper functions ("tools") that
an LLM agent can invoke to retrieve information needed to answer questions about
cash-conversion-cycle data stored in the synthetic_finance.db SQLite database.

Each function is intentionally narrow in scope so that the agent usually needs
more than one call (a multi-hop reasoning chain) to arrive at the final answer.
The agent is *not* given direct SQL access; instead it must utilise these
abstracted helper functions.
"""

import json
import os
import sqlite3
from typing import List, Union

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools to the LLM)
# ---------------------------------------------------------------------------

def _query_one(query: str, params: tuple) -> Union[float, int, None]:
    """Run a SQL query expected to return a single scalar value."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """
    Return a list of all fiscal years for which cash-conversion-cycle data is
    present in the database.
    """
    rows = _query_all("SELECT year FROM cash_conversion_cycle ORDER BY year;", ())
    return [row[0] for row in rows]


def get_cash_conversion_cycle(year: int) -> float:
    """
    Given a fiscal *year* (e.g. 2016) return the corresponding cash conversion
    cycle in days.
    """
    value = _query_one(
        "SELECT cycle_days FROM cash_conversion_cycle WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No cash conversion cycle data found for year {year}.")
    return float(value)


# A small registry so that smol-agents can introspect the tools automatically.
TOOLS = {
    "list_available_years": list_available_years,
    "get_cash_conversion_cycle": get_cash_conversion_cycle,
}


def get_tool(tool_name: str):
    """Utility: fetch a tool by name (used by the agent wiring code)."""
    try:
        return TOOLS[tool_name]
    except KeyError:
        raise ValueError(f"Tool '{tool_name}' is not defined.")
