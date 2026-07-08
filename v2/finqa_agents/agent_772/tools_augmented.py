#!/usr/bin/env python3
"""
tools_augmented.py

This module exposes a *richer* set of high-level helper functions that sit on
 top of the augmented SQLite database produced by
 *synthetic_db_generator_augmented.py*.

Design goals
------------
1.  Preserve *abstraction*:  the raw SQL layer is never exposed to an agent.
2.  Require *multi-hop* reasoning:  the information needed to compute the
    target answer (percentage share of the *allowance for borrowed funds* in
    total AFUDC for 2016) cannot be fetched with a single tool call.  Instead
    the user must:
        a) discover the correct metric → metric_id mapping, then
        b) fetch the numeric value for the desired year, and finally
        c) perform the arithmetic computation on their side.
3.  Introduce several *decoy* helpers that return plausible but irrelevant
    data so that naïve agents may be led astray.

Public tools (visible to the agent)
-----------------------------------
• list_years()                           → List[int]
• list_afudc_metric_names()              → List[str]
• get_metric_id(metric_name: str)        → int
• get_afudc_amount(year: int,
                   metric_id: int)       → float
• get_environmental_reserve(year: int)   → float          # decoy
• get_derivative_position(as_of: str)    → float          # decoy

Only the first four are required to derive the ground-truth answer, but the
presence of the latter two makes the search space noisier.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")  # default location

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _require_db_exists() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The SQLite database 'synthetic_finance.db' was not found in the "
            "current working directory.  Make sure to run the appropriate "
            "generator script before calling the tools."
        )


def _get_connection() -> sqlite3.Connection:
    _require_db_exists()
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_years() -> List[int]:
    """Return all calendar years that appear anywhere in the *years* table."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM years ORDER BY year;")
        return [int(row[0]) for row in cur.fetchall()]


def list_afudc_metric_names() -> List[str]:
    """Return the names of *all* metrics that belong to the 'afudc' category."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM metrics WHERE category = 'afudc' ORDER BY name;"
        )
        return [row[0] for row in cur.fetchall()]


def get_metric_id(metric_name: str) -> int:
    """Translate a *metric_name* into its internal integer identifier.

    Raises
    ------
    LookupError  – if the provided name does not exist in the *metrics* table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"Metric name not found: {metric_name!r}")
        return int(row[0])


def get_afudc_amount(year: int, metric_id: int) -> float:
    """Return the AFUDC amount (in millions of USD) for the given year/metric.

    Parameters
    ----------
    year : int
        Calendar year, e.g. 2016.
    metric_id : int
        Primary-key of the metric in the *metrics* table, typically obtained
        via `get_metric_id()`.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.amount
            FROM   afudc_amounts AS a
            JOIN   years AS y   ON a.year_id   = y.id
            WHERE  y.year       = ?
              AND  a.metric_id  = ?;
            """,
            (year, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError(
                f"No AFUDC amount found for year={year}, metric_id={metric_id}."
            )
        return float(row[0])


# -------------------------------  decoy helpers  ---------------------------

def get_environmental_reserve(year: int) -> float:
    """Return the environmental reserve for a given year (irrelevant decoy)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT r.reserve
            FROM   environmental_reserves AS r
            JOIN   years               AS y ON r.year_id = y.id
            WHERE  y.year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"No environmental reserve recorded for year {year}.")
        return float(row[0])


def get_derivative_position(as_of: str) -> float:
    """Return the derivative *position* for a specific trade date (decoy)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT position FROM derivative_positions WHERE as_of = ?;",
            (as_of,),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError(
                f"No derivative position available for the date {as_of}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Public export list – makes it easy for smol-agents to auto-register tools.
# ---------------------------------------------------------------------------
__all__ = [
    "list_years",
    "list_afudc_metric_names",
    "get_metric_id",
    "get_afudc_amount",
    "get_environmental_reserve",  # decoy
    "get_derivative_position",    # decoy
]
