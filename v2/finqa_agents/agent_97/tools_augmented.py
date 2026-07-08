"""Augmented toolset wrapping the richer synthetic_finance.db schema.
Each exposed function is designed to be a *small* abstraction so that an
agent must compose several of them to solve the task.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Constants & internal helpers (NOT exposed)
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")


def _get_connection(db_path: str = DEFAULT_DB_PATH):
    """Return a *read-only* SQLite connection to prevent modifications."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# Simple cursor helper -----------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> tuple:
    row = _fetchall(query, params)
    if not row:
        raise ValueError("No data returned from DB for given parameters.")
    return row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_runs_for_year(year: int) -> List[int]:
    """Return *all* run_ids that belong to the requested calendar year."""
    rows = _fetchall("SELECT run_id FROM calculation_run WHERE year = ?;", (year,))
    return [r[0] for r in rows]


def get_run_details(run_id: int) -> Dict[str, Union[str, int]]:
    """Return a dictionary with meta-data about a calculation run.

    Keys in the dictionary:
        - year (int)
        - version (str)  e.g. 'prelim', 'final', ...
        - status (str)   e.g. 'completed', 'failed'
        - created_at (str ISO-8601 timestamp)
    """
    row = _fetchone(
        "SELECT year, version, status, created_at FROM calculation_run WHERE run_id = ?;",
        (run_id,),
    )
    year, version, status, created_at = row
    return {
        "year": year,
        "version": version,
        "status": status,
        "created_at": created_at,
    }


def get_diversification_benefit_for_run(run_id: int) -> float:
    """Return the diversification benefit figure (in millions) for a given run."""
    (value,) = _fetchone(
        "SELECT benefit_million FROM diversification_benefit WHERE run_id = ?;", (run_id,)
    )
    return float(value)


def compute_difference(value_new: float, value_old: float) -> float:
    """Arithmetic difference *new − old* (positive means increase)."""
    return value_new - value_old


def round_to_int(value: float) -> int:
    """Round a float to the nearest integer (ties to even)."""
    return int(round(value))

# --- Distraction / supportive tools ----------------------------------------

def list_failed_runs(year: int) -> List[int]:
    """Return run_ids that finished with *failed* status for the given year."""
    rows = _fetchall(
        "SELECT run_id FROM calculation_run WHERE year = ? AND status = 'failed';",
        (year,),
    )
    return [r[0] for r in rows]


def get_var_component_breakdown(run_id: int) -> List[Tuple[str, float]]:
    """Return a list of (component, value_million) tuples for the requested run."""
    rows = _fetchall(
        "SELECT component, value_million FROM var_component_breakdown WHERE run_id = ?;",
        (run_id,),
    )
    return [(comp, float(val)) for comp, val in rows]


# ---------------------------------------------------------------------------
# Tool registry required by smol-agents
# ---------------------------------------------------------------------------
ALL_TOOLS = [
    list_runs_for_year,
    get_run_details,
    get_diversification_benefit_for_run,
    compute_difference,
    round_to_int,
    # Distraction tools (listed so the agent *could* call them):
    list_failed_runs,
    get_var_component_breakdown,
]
