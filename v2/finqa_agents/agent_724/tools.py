import os
import sqlite3
from typing import Union

"""
A minimal set of high-level helpers ("tools") that an LLM agent can call to
retrieve or derive the information required to answer the question:
    "What is the approximately number of vehicles that were converted to
     compressed natural gas?"

We purposefully expose **only** narrow, task-oriented abstractions instead of a
raw SQL console so that the agent has to combine several tools (multi-hop
reasoning) to arrive at the solution.

Each public function is meant to be callable by name from an agent and therefore
contains a concise docstring that describes its purpose in natural language.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed)
# ---------------------------------------------------------------------------
_DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _query_single_value(query: str, params: tuple = ()) -> Union[int, float]:
    """Utility to run a SELECT returning a single scalar value."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Requested value not found in the synthetic DB.")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Publicly exposed agent tools
# ---------------------------------------------------------------------------

def get_companywide_vehicle_count() -> int:
    """Return the total size of the company fleet (number of vehicles)."""
    query = "SELECT vehicle_count FROM fleet_by_business WHERE business_unit = 'total';"
    return int(_query_single_value(query))


def get_fleet_cng_share_percent() -> float:
    """Return the percentage of the fleet that operates on compressed natural gas (CNG)."""
    query = "SELECT value_num FROM fleet_metrics WHERE metric = 'cng_share_percent';"
    return float(_query_single_value(query))


def calculate_absolute_number_from_percentage(percentage: float, absolute_total: int) -> int:
    """Given a percentage (0-100) and an absolute total, compute the rounded absolute number.

    Rounds to the nearest integer using standard Python rounding rules.
    """
    return int(round(absolute_total * (percentage / 100.0)))


# A simple registry that an external orchestrator/agent framework could scrape
# to learn which callables are available (optional but convenient).
__all__ = [
    "get_companywide_vehicle_count",
    "get_fleet_cng_share_percent",
    "calculate_absolute_number_from_percentage",
]