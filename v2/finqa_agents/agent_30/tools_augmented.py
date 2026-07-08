"""tools_augmented.py
Extended set of helper tools for interacting with the *augmented* synthetic
SQLite database created by ``synthetic_db_generator_augmented.py``.

The goal of this module is to expose only *high-level* domain-oriented helper
functions.  An LLM agent must chain several of these tools together to
reconstruct the numbers required to answer the question, which makes the
environment more challenging than the initial version.

Important design notes
----------------------
1.  The database schema is *not* exposed – the agent has no direct SQL
    access.  It can only work through the abstractions defined here.
2.  The line-item "total trade receivables" does **not** exist explicitly in
    the database.  Instead, an agent must:
       • discover which *components* constitute that total for a given year
         (hint: billed + unbilled)
       • fetch the individual component values
       • sum them up
       • compare across years to compute a percentage change
3.  Several distraction tools are provided (e.g., FX rates) that are *not*
    required for the golden solution but may tempt a less robust agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _require_db() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found.  Run the "
            "synthetic_db_generator_augmented.py script first."
        )


def _query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _query_single(query: str, params: Tuple) -> float:
    rows = _query_all(query, params)
    if not rows:
        raise ValueError("Requested data not found in DB")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Tools EXPOSED to the agent
# ---------------------------------------------------------------------------

# === 1. Discovery helpers ==================================================

def list_available_years() -> List[int]:
    """Return an **ascending** list of fiscal years for which *any*
    receivable component is stored in the database."""
    rows = _query_all(
        "SELECT DISTINCT year FROM receivable_components ORDER BY year ASC"
    )
    return [int(r[0]) for r in rows]


def list_receivable_components(year: int) -> List[str]:
    """Given a fiscal year, list all component names that make up the trade
    receivables figure (e.g., "billed", "unbilled", "allowance").  The order
    of components is alphabetical for determinism."""
    rows = _query_all(
        "SELECT component FROM receivable_components WHERE year = ? ORDER BY component ASC",
        (year,),
    )
    if not rows:
        raise ValueError(f"No receivable components found for year {year}")
    return [str(r[0]) for r in rows]

# === 2. Value retrieval =====================================================

def get_receivable_component_amount(year: int, component: str) -> float:
    """Retrieve the numerical amount (in **millions of USD**) for a specific
    receivable *component* in a given fiscal year."""
    return _query_single(
        "SELECT amount FROM receivable_components WHERE year = ? AND component = ?",
        (year, component),
    )

# === 3. Generic math helpers ===============================================

def compute_sum(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric values."""
    return float(sum(values))


def calculate_percentage_change(current_value: float, prior_value: float) -> float:
    """Standard percentage-change formula: ``(current − prior) / prior × 100``.

    The function returns the *raw* decimal percentage without rounding so the
    caller can decide the desired precision.
    """
    if prior_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change relative to zero.")
    return (current_value - prior_value) / prior_value * 100

# === 4. Distraction / auxiliary tools ======================================

def list_available_currencies() -> List[str]:
    """Return a list of currency codes for which FX rates are stored.  **Not
    required** for solving the main task but exposed to increase search
    space complexity."""
    rows = _query_all("SELECT DISTINCT currency FROM fx_rates ORDER BY currency")
    return [str(r[0]) for r in rows]


def get_fx_rate(currency: str, year: int) -> float:
    """Retrieve the exchange rate (currency → USD) for a given year.  Purely
    a distractor for the current QA task."""
    return _query_single(
        "SELECT rate_to_usd FROM fx_rates WHERE currency = ? AND year = ?",
        (currency, year),
    )
