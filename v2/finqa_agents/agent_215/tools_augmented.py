"""
Augmented tools layer for the synthetic finance benchmark
=========================================================
These helper functions constitute the *only* interface an autonomous agent has
at inference-time.  They purposely hide all SQL details so the agent must
reason about **which** tool to call, in which order, and how to combine the
returned pieces of information in order to derive the final answer.

Compared with the minimal toolset in tools.py, the functions below map to the
*richer* schema produced by `synthetic_db_generator_augmented.py` and introduce
extra branches (distractors) so that the search space becomes larger.

Design philosophy
-----------------
1.  Multi-hop reasoning is enforced: no single tool yields the desired figure
    directly.  For instance, yearly catastrophe losses must be reconstructed
    from four quarterly numbers via a dedicated `sum_numbers` arithmetic tool
    before the delta can be computed with `compute_difference`.
2.  Several additional functions expose irrelevant (yet realistic) data such
    as financial KPIs or FX rates.  These act as decoys and are **not** needed
    for the benchmark question.
3.  A seemingly useful helper `convert_millions_to_thousands` is provided even
    though the reference answer is expressed in millions.  Agents must decide
    whether using it is appropriate.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# Low-level helpers (internal)
# ---------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _get_conn():
    """Return a *read-only* connection to the SQLite DB.

    The row factory is left as default (tuple rows) to keep things simple.
    """
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# Core tools required to solve the task
# ---------------------------------------------------------------------------

def list_calendar_years() -> List[int]:
    """Return all calendar years for which *any* data exists (ascending)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT calendar_year FROM years ORDER BY calendar_year")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_year_id(calendar_year: int) -> int:
    """Return the surrogate key (id) for *calendar_year*.

    Raises ValueError if the year is not present so that an agent can catch the
    failure and take corrective action.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM years WHERE calendar_year = ?", (calendar_year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Calendar year {calendar_year} not found in database")
    return int(row[0])


def get_quarterly_catastrophe_losses(year_id: int) -> List[float]:
    """Return the four quarterly catastrophe losses for *year_id* (in millions).

    The returned list is ordered by quarter (1-4).  If fewer than four entries
    are present a ValueError is raised.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, loss_millions
              FROM quarterly_catastrophe_losses
             WHERE year_id = ?
             ORDER BY quarter
            """,
            (year_id,),
        )
        rows = cur.fetchall()
    if len(rows) != 4:
        raise ValueError(
            f"Expected 4 quarterly rows for year_id={year_id}, found {len(rows)}"
        )
    # rows: List[tuple[int, float]]  -> we only need the loss values
    return [float(r[1]) for r in rows]


def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of *values* (helper arithmetic tool)."""
    return sum(values)


def compute_difference(value_a: float, value_b: float) -> float:
    """Return *value_a – value_b* (dedicated diff tool)."""
    return value_a - value_b


def convert_millions_to_thousands(value_millions: float) -> float:
    """Convert a monetary amount expressed in millions to thousands (×1000).

    Included to enlarge the tool space; **not** required for the current task.
    """
    return value_millions * 1000

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the benchmark answer)
# ---------------------------------------------------------------------------

def list_available_kpis() -> List[str]:
    """Return distinct KPI names present in the financial_kpi table."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT kpi_name FROM financial_kpi ORDER BY kpi_name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_financial_kpi(year: int, kpi_name: str) -> float:
    """Return the value of *kpi_name* for *year* (distractor)."""
    year_id = get_year_id(year)
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT kpi_value
              FROM financial_kpi
             WHERE year_id = ? AND kpi_name = ?
            """,
            (year_id, kpi_name),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"KPI '{kpi_name}' not found for year {year}")
    return float(row[0])


def get_fx_rate(from_ccy: str, to_ccy: str, year: int) -> float:
    """Return the FX rate from *from_ccy* to *to_ccy* for *year* (distractor)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rate
              FROM currency_rates
             WHERE from_ccy = ? AND to_ccy = ? AND effective_year = ?
            """,
            (from_ccy.upper(), to_ccy.upper(), year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No FX rate {from_ccy}->{to_ccy} for year {year} in database"
        )
    return float(row[0])
