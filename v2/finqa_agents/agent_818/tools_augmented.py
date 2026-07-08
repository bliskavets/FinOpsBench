"""
Augmented Toolset – Financial Interest-Rate Sensitivity Playground
===============================================================
All functions below are *tools* that an autonomous agent can invoke in order
to navigate the richer database produced by `synthetic_db_generator_augmented.py`.
Each tool is deliberately quite small in scope so that solving the overall
problem requires chaining several of them together (multi-hop reasoning).

*Important implementation notes*
• Each call opens its own *read-only* SQLite connection so that the DB cannot
  be corrupted by a rogue agent.
• Only the minimal set of columns needed for the task are exposed.  The raw
  schema remains hidden from the agent – they must rely on these abstractions.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location written by the DB generator

# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Utility wrapper that executes a SELECT and returns all rows."""
    conn = sqlite3.connect(DB_PATH, uri=False, check_same_thread=False)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Tool 1 – catalogue available parallel-shift magnitudes
# ---------------------------------------------------------------------------

def list_available_bp_shifts() -> List[int]:
    """
    Return a sorted list of every *basis-point* magnitude (e.g. 50, 100, 150 …)
    for which an interest-rate sensitivity scenario exists.
    This enables an agent to discover that the database contains the required
    100-bp scenario – but also several distractors.
    """
    rows = _fetchall("SELECT DISTINCT bp_shift FROM scenario_shift ORDER BY bp_shift ASC;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Tool 2 – resolve scenario identifier from shift size
# ---------------------------------------------------------------------------

def get_scenario_id_for_shift(bp_shift: int) -> int:
    """
    Translate a *basis-point shift* (e.g. 100) into the internal `scenario_id`.
    Raises `ValueError` if the requested magnitude does not exist.
    """
    rows = _fetchall(
        "SELECT id FROM scenario_shift WHERE bp_shift = ?;",
        (bp_shift,),
    )
    if not rows:
        raise ValueError(f"No scenario registered for a {bp_shift}-bp shift.")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Tool 3 – enumerate fiscal years for a given scenario
# ---------------------------------------------------------------------------

def list_years_for_scenario(scenario_id: int) -> List[int]:
    """
    Return every fiscal year for which sensitivity data are present under the
    specified `scenario_id`.
    """
    rows = _fetchall(
        "SELECT year FROM annual_interest_sensitivity WHERE scenario_id = ? ORDER BY year ASC;",
        (scenario_id,),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Tool 4 – retrieve consolidated interest-cost sensitivity figure
# ---------------------------------------------------------------------------

def get_core_interest_increase_mil(year: int, scenario_id: int) -> float:
    """
    For a particular `year` and `scenario_id` return the *consolidated* (core)
    increase in annual interest cost expressed in millions of USD.
    """
    rows = _fetchall(
        """
        SELECT core_interest_increase_mil
        FROM annual_interest_sensitivity
        WHERE year = ? AND scenario_id = ?;
        """,
        (year, scenario_id),
    )
    if not rows:
        raise ValueError(
            f"Missing core interest sensitivity for year={year}, scenario={scenario_id}.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Tool 5 – retrieve JV (joint-venture) interest-cost sensitivity (distractor)
# ---------------------------------------------------------------------------

def get_jv_interest_increase_mil(year: int, scenario_id: int) -> float:
    """
    Same signature as Tool 4 but returns the *joint-venture* component, which is
    **not** required to answer the exam question.  It exists purely to add a
    plausible yet irrelevant branch to the reasoning tree.
    """
    rows = _fetchall(
        """
        SELECT jv_interest_increase_mil
        FROM annual_interest_sensitivity
        WHERE year = ? AND scenario_id = ?;
        """,
        (year, scenario_id),
    )
    if not rows:
        raise ValueError(
            f"Missing JV interest sensitivity for year={year}, scenario={scenario_id}.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Tool 6 – generic averaging helper
# ---------------------------------------------------------------------------

def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of `numbers`.  Empty list → 0.0."""
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)

# ---------------------------------------------------------------------------
# Tool 7 – irrelevant debt instrument catalogue (noise)
# ---------------------------------------------------------------------------

def list_debt_instruments() -> List[str]:
    """
    Provide the names of various outstanding debt instruments.  This is pure
    noise with respect to the target task but mimics a realistic data-rich
    environment.
    """
    rows = _fetchall("SELECT instrument_name FROM debt_instruments ORDER BY id ASC;")
    return [r[0] for r in rows]
