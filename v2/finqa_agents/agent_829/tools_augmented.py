"""tools_augmented.py

Augmented tool-set that operates on the richer schema produced by
synthetic_db_generator_augmented.py.  The schema stores *component* metrics
(DSO, DIO, DPO) rather than the cash-conversion-cycle (CCC) itself, which
forces an agent to retrieve multiple pieces of information and combine them to
arrive at the answer.

Every public function in this module is a *tool* that can be called by an LLM
agent via the smol-agents framework.  The tools purposefully expose only small
pieces of information so that several calls (and therefore several reasoning
steps) are required before the final answer can be generated.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _connect()
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return the *names* of all metrics present in the database."""
    rows = _fetchall("SELECT name FROM metrics ORDER BY name;")
    return [row[0] for row in rows]


def list_years_for_metric(metric_name: str) -> List[int]:
    """Return a sorted list of fiscal years for which *metric_name* has a value."""
    rows = _fetchall(
        """
        SELECT y.year
        FROM yearly_metric_values AS y
        JOIN metrics AS m ON m.id = y.metric_id
        WHERE m.name = ?
        ORDER BY y.year;""",
        (metric_name,),
    )
    return [row[0] for row in rows]


def get_metric_value(metric_name: str, year: int) -> float:
    """Return the numeric *value* of *metric_name* for a given *year* (in days)."""
    rows = _fetchall(
        """
        SELECT y.value
        FROM yearly_metric_values AS y
        JOIN metrics AS m ON m.id = y.metric_id
        WHERE m.name = ? AND y.year = ?;""",
        (metric_name, year),
    )
    if not rows:
        raise ValueError(f"No data for metric '{metric_name}' in year {year}.")
    return float(rows[0][0])


# Convenience helpers to steer an LLM towards the relevant component metrics.


def list_cash_conversion_cycle_components() -> List[str]:
    """Return the *standard* component metrics that constitute the CCC formula.

    The CCC (cash conversion cycle) is typically defined as:
        CCC = DSO + DIO – DPO
    Hence the three component metrics are returned in a fixed order so that an
    agent can iterate over them deterministically if it so wishes.
    """

    return ["DSO", "DIO", "DPO"]


# Registry expected by smol-agents ------------------------------------------------

TOOLS: Dict[str, callable] = {
    "list_available_metrics": list_available_metrics,
    "list_years_for_metric": list_years_for_metric,
    "get_metric_value": get_metric_value,
    "list_cash_conversion_cycle_components": list_cash_conversion_cycle_components,
}


def get_tool(tool_name: str):
    try:
        return TOOLS[tool_name]
    except KeyError:
        raise ValueError(f"Tool '{tool_name}' is not defined.")
