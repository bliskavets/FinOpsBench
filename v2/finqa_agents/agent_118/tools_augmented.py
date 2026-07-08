#!/usr/bin/env python3
"""
tools_augmented.py

A richer collection of helper functions ("tools") that allow an agent to
navigate the *augmented* synthetic finance database that is produced by
`synthetic_db_generator_augmented.py`.

The design goal is to expose information in a way that requires **several
independent tool calls** in order to obtain the numbers that matter for the
question

    "what is the fluctuation of the credit spread in 2008 and 2009 , in basis points?"

Key ideas for multi-hop reasoning
---------------------------------
1.  The raw sensitivities live in the table `credit_spread_sensitivity_snapshot`
    *keyed by an internal `year_id`*, not by the calendar year itself.  Agents
    must therefore first resolve the calendar year into the corresponding
    internal identifier (or work with higher-level helper functions that
    abstract this away).

2.  Every calendar year contains *multiple* snapshot rows at different dates
    and for different tenors.  Only the **parallel-shift (tenor_months = 0) end
    of year (snapshot_date = 'YYYY-12-31')** rows are relevant, but the agent
    has to filter them out explicitly.

3.  We provide general-purpose list/selection helpers instead of one monolithic
    "give-me-the-answer" function so that tool usage is necessarily broken into
    distinct reasoning steps.

4.  A few completely irrelevant tools (e.g. VIX statistics) are exposed to
    increase the chance of distraction.

All database access is encapsulated – direct SQL execution by the agent is not
allowed.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Locate the SQLite DB.  Same convention as in the minimal tool set: the
# environment variable FINANCE_DB_PATH can override the default path.  By
# default we look for a file called "synthetic_finance.db" living alongside
# this module.
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.getenv("FINANCE_DB_PATH", Path(__file__).parent / "synthetic_finance.db"))

###############################################################################
# Internal low-level helpers (not exported)
###############################################################################

def _connect():
    """Return a context-managed sqlite3 connection to the finance DB."""
    return sqlite3.connect(str(_DB_PATH))

###############################################################################
# Public tools
###############################################################################

def list_credit_spread_snapshots_for_year(year: int) -> List[Dict[str, Union[str, int, float]]]:
    """Return *all* credit-spread sensitivity snapshots for the given calendar
    `year`.

    Result is a list of dictionaries, each with the keys:
        • snapshot_date    (ISO-8601 str)
        • tenor_months     (int)
        • sensitivity_musd (float)
    The list is unsorted; callers can filter or sort as needed.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT css.snapshot_date, css.tenor_months, css.sensitivity_musd
            FROM credit_spread_sensitivity_snapshot AS css
            JOIN calendar_year AS cy ON cy.id = css.year_id
            WHERE cy.year = ?
            """,
            (year,),
        )
        rows = cur.fetchall()

    # Convert to friendly structure
    return [
        {
            "snapshot_date": row[0],
            "tenor_months": int(row[1]),
            "sensitivity_musd": float(row[2]),
        }
        for row in rows
    ]

def filter_parallel_eoy_snapshots(snapshot_list: List[Dict[str, Union[str, int, float]]]) -> List[Dict[str, Union[str, int, float]]]:
    """Given a list of snapshot dictionaries (as returned by
    `list_credit_spread_snapshots_for_year`), keep only those rows that

        • have tenor_months == 0 (parallel shift of entire curve)
        • have snapshot_date ending in "-12-31" (end-of-year measurement)

    A **new** list is returned; the original list remains unchanged.
    """
    result: List[Dict[str, Union[str, int, float]]] = []
    for snap in snapshot_list:
        if snap["tenor_months"] == 0 and snap["snapshot_date"].endswith("-12-31"):
            result.append(snap)
    return result

def extract_single_sensitivity(snapshot_list: List[Dict[str, Union[str, int, float]]]) -> float:
    """Utility that asserts that *exactly one* snapshot is present in the list
    and returns its `sensitivity_musd` value.  Raises ValueError otherwise."""
    if len(snapshot_list) != 1:
        raise ValueError(
            f"Expected exactly one snapshot, found {len(snapshot_list)} – cannot determine unique value."
        )
    return float(snapshot_list[0]["sensitivity_musd"])

def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute percentage change from `old_value` to `new_value` and round to one
    decimal place (float).

    Formula: ((new − old) / old) * 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    pct = (float(new_value) - float(old_value)) / float(old_value) * 100.0
    return round(pct, 1)

# ---------------------------------------------------------------------------
# Distractor / non-essential tools (these do *not* help to solve the target
# question but are exposed to the agent to raise the difficulty level).
# ---------------------------------------------------------------------------

def average_vix_for_year(year: int) -> float:
    """Return the average closing VIX value for the specified calendar `year`.
    The data come from the `market_volatility_noise` table and are *irrelevant*
    to answering the credit-spread question, but might look attractive to an
    unwary agent.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(vix_close)
            FROM market_volatility_noise
            WHERE substr(metric_date, 1, 4) = ?
            """,
            (str(year),),
        )
        (avg_val,) = cur.fetchone()
    return round(float(avg_val), 2) if avg_val is not None else float("nan")

def list_available_years() -> List[int]:
    """Return a list of all calendar years for which *any* credit-spread
    sensitivity snapshot exists in the database.  This is largely auxiliary
    information and not strictly needed for the main computation."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM calendar_year ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]

###############################################################################
# Metadata for agent frameworks – declare the public callables that the agent
# runtime is allowed to invoke.
###############################################################################

__all__ = [
    # Core path to the answer (must be used in combination)
    "list_credit_spread_snapshots_for_year",
    "filter_parallel_eoy_snapshots",
    "extract_single_sensitivity",
    "calculate_percentage_change",

    # Distractions / auxiliary
    "average_vix_for_year",
    "list_available_years",
]