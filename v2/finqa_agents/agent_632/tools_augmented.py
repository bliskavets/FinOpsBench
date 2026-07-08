"""Extended tools for the *augmented* synthetic finance database.

The public call-ables in this file are the only interface an LLM agent will see.
They are intentionally kept fairly granular so that the agent needs to chain
several of them in order to reach the final answer (percentage decline between
2011 and 2012 of the weighted-average estimated fair value of stock option
awards).

To make the environment richer, several extra helper tools are included that
expose data which is *not* necessary for the correct answer.  A well-behaved
agent therefore has to decide which information is actually useful.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################


def _connect():
    """Return a context-managed SQLite connection to the synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Run synthetic_db_generator first."
        )
    return sqlite3.connect(str(_DB_PATH))


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> tuple | None:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()

###############################################################################
# Public tool functions
###############################################################################


def list_grant_ids_for_year(year: int) -> List[int]:
    """Return all stock-option grant IDs that belong to a given calendar year."""
    rows = _fetchall(
        "SELECT grant_id FROM stock_option_grants WHERE year = ? ORDER BY grant_id;",
        (year,),
    )
    return [int(r[0]) for r in rows]


def list_valuation_metrics_for_grant(grant_id: int) -> List[str]:
    """List the valuation metrics that are available for a specific grant ID."""
    rows = _fetchall(
        "SELECT DISTINCT valuation_metric FROM stock_option_valuations WHERE grant_id = ?;",
        (grant_id,),
    )
    return [str(r[0]) for r in rows]


def get_valuation_for_grant(grant_id: int, metric: str) -> float | None:
    """Return the numeric value of a given *metric* for a single grant.

    If the metric does not exist for the grant the function returns *None* so
    the agent can decide how to proceed.
    """
    row = _fetchone(
        """
        SELECT value FROM stock_option_valuations
        WHERE grant_id = ? AND valuation_metric = ?;
        """,
        (grant_id, metric),
    )
    return None if row is None else float(row[0])


def compute_average(numbers: List[float], decimals: int = 4) -> float:
    """Return the arithmetic mean of *numbers* rounded to a given precision."""
    if not numbers:
        raise ValueError("Cannot compute average of empty list")
    return round(sum(numbers) / len(numbers), decimals)


def compute_percentage_decline(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute percentage decline from *old_value* to *new_value*.

    Returns a human-readable string such as "10.8%".
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero")
    pct = (old_value - new_value) / old_value * 100
    return f"{round(pct, decimals):.{decimals}f}%"

###############################################################################
# Distraction / supplementary tools (not required for the answer)
###############################################################################


def list_yearly_volatility_metrics(year: int) -> Dict[str, float]:
    """Return a dictionary of volatility-related metrics for a given year.

    This tool is *not* necessary for the core calculation but may attract an
    inattentive agent.
    """
    rows = _fetchall(
        "SELECT metric, value FROM yearly_volatility_assumptions WHERE year = ?;",
        (year,),
    )
    return {str(metric): float(val) for metric, val in rows}


def get_available_valuation_metrics() -> List[str]:
    """Return the list of distinct valuation metrics present in the database."""
    rows = _fetchall("SELECT DISTINCT valuation_metric FROM stock_option_valuations;")
    return [str(r[0]) for r in rows]
