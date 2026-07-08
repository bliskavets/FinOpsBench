"""
Tools – Augmented version
=========================
Expose a richer (and slightly more confusing) set of helper functions
built on top of the augmented SQLite schema produced by
``synthetic_db_generator_augmented.py``.

Guiding ideas while crafting this module
---------------------------------------
1. Keep *all* access abstract – the agent never sees raw SQL, only
   meaningful helpers.
2. Provide **multiple-hop** access to the number the benchmark cares
   about (‶carrying_value″).  Concretely, the agent must:
      a. Discover the period-id that corresponds to a fiscal year.
      b. Request the monetary amount for that period **and** a specific
         measure name.
      c. Inspect several candidate years and compute a maximum.
3. Introduce *decoy* tools that surface collateral data or other risk
   measures which are irrelevant to the task, raising the difficulty.

IMPORTANT: All monetary figures stored in the DB are in **millions**.

"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default file produced by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_conn():
    """Return a new SQLite connection (auto-commits are irrelevant – read-only).
    The connection is created with ``check_same_thread=False`` so that the
    LLM tool-calling runtime (often multi-threaded) does not raise an
    exception – even though we expect single-thread usage here.
    """
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _fetchall(query: str, params: Tuple | List | None = None):
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params or [])
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools that are *actually* useful for the benchmark question
# ---------------------------------------------------------------------------

def list_last_n_fiscal_years(n: int = 4) -> List[int]:
    """Return a descending list with the most recent *n* fiscal years
    present in the reporting_periods table.
    """
    rows = _fetchall(
        "SELECT year FROM reporting_periods WHERE label='FY' ORDER BY year DESC LIMIT ?;",
        (n,),
    )
    return [int(r[0]) for r in rows]


def get_period_id_by_year(year: int) -> int:
    """Return the *period_id* that corresponds to the provided fiscal year.

    Raises
    ------
    ValueError  – if the year does not exist in the DB.
    """
    rows = _fetchall(
        "SELECT period_id FROM reporting_periods WHERE year=? AND label='FY';",
        (year,),
    )
    if not rows:
        raise ValueError(f"No fiscal-year reporting period found for {year}.")
    return int(rows[0][0])


def list_available_measure_types() -> List[str]:
    """Return the list of *all* recognised risk-measure names in the DB."""
    rows = _fetchall("SELECT name FROM risk_measure_types ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_measure_amount(period_id: int, measure_type: str) -> int:
    """Return the *amount (in millions)* for the given ``measure_type`` during
    the specified ``period_id`` (unique per pair).
    """
    rows = _fetchall(
        """
        SELECT amount_millions
        FROM derivative_credit_risk_measures AS m
        JOIN risk_measure_types      AS t ON t.measure_type_id = m.measure_type_id
        WHERE m.period_id=? AND t.name=?;
        """,
        (period_id, measure_type),
    )
    if not rows:
        raise ValueError(
            f"No amount found for period_id={period_id} and measure='{measure_type}'."
        )
    return int(rows[0][0])


def convert_millions_to_billions(value_millions: int | float) -> float:
    """Utility conversion helper (simple but handy in multi-hop plans)."""
    return value_millions / 1000.0

# ---------------------------------------------------------------------------
# Extra / distraction tools (not needed to answer the benchmark)
# ---------------------------------------------------------------------------

def get_collateral_total_for_year(year: int, direction: str = "received") -> int:
    """Return the total collateral (in millions) *received* or *posted* for the
    given fiscal year.  Pure distraction – the answer does not require it.
    """
    direction = direction.lower()
    if direction not in {"received", "posted"}:
        raise ValueError("direction must be 'received' or 'posted'")

    rows = _fetchall(
        """
        SELECT SUM(c.amount_mm)
        FROM collateral_movements AS c
        JOIN reporting_periods   AS p ON p.period_id = c.period_id
        WHERE p.year=? AND p.label='FY' AND c.direction=?;
        """,
        (year, direction),
    )
    return int(rows[0][0] or 0)


def list_noise_measures_for_year(year: int) -> List[Tuple[str, int]]:
    """Return *all* risk-measure types (except 'carrying_value') with their
    amounts for the supplied year.  Another distraction helper.
    """
    rows = _fetchall(
        """
        SELECT t.name, m.amount_millions
        FROM derivative_credit_risk_measures AS m
        JOIN risk_measure_types      AS t ON t.measure_type_id = m.measure_type_id
        JOIN reporting_periods       AS p ON p.period_id = m.period_id
        WHERE p.year=? AND p.label='FY' AND t.name <> 'carrying_value';
        """,
        (year,),
    )
    return [(r[0], int(r[1])) for r in rows]

# ---------------------------------------------------------------------------
# A convenience alias (some agents might appreciate shorter names)
# ---------------------------------------------------------------------------
get_amount = get_measure_amount
