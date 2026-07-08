"""
Augmented set of tools that operate on the synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The schema is intentionally more relational and noisy than the minimal one; the
helper functions below give an agent *some* of the power required to navigate
through that noise while still forcing multi-hop reasoning.

All amounts returned by the helpers that expose *money* are expressed in the
original unit stored in the DB ("million" or "billion").  A dedicated helper
`normalise_amount_to_billions` must be used to put everything on the same scale.

NOTE: Direct, raw SQL access is **not** provided.  Each helper encapsulates one
concrete sub-task that an agent may need on the path to the final answer.
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple, Dict

###############################################################################
#                                   CONFIG                                    #
###############################################################################

DB_PATH: str = "synthetic_finance.db"

###############################################################################
#                               DB UTILITIES                                  #
###############################################################################

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Internal helper to execute a SELECT that returns at most one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
#                                   TOOLS                                     #
###############################################################################

# --- Metadata helpers -------------------------------------------------------

def get_report_id(report_date: str) -> Optional[int]:
    """
    Return the internal numeric ID that corresponds to a given report_date
    (format YYYY-MM-DD).  Returns None if the date is not stored in the DB.
    """
    row = _fetch_one("SELECT id FROM reports WHERE report_date = ?", (report_date,))
    return None if row is None else int(row[0])


def list_cost_types_for_report(report_date: str) -> List[str]:
    """
    Return a list with the *names* of every cost_type recorded for
    `report_date`.
    """
    rows = _fetch_all(
        """
        SELECT ct.name
        FROM unrecognized_costs uc
        JOIN reports r  ON uc.report_id = r.id
        JOIN cost_types ct ON uc.cost_type_id = ct.id
        WHERE r.report_date = ?
        ORDER BY ct.name
        """,
        (report_date,),
    )
    return [r[0] for r in rows]

# --- Core financial data helpers -------------------------------------------

def get_unrecognized_cost(report_date: str, cost_type: str) -> Optional[Dict[str, str]]:
    """
    Fetch the *raw* unrecognized compensation cost for a given date & cost type.

    Returns a dict like:  {"amount": 1.6, "unit": "billion"}
    or None if not found.
    """
    row = _fetch_one(
        """
        SELECT uc.amount, uc.unit
        FROM unrecognized_costs uc
        JOIN reports r  ON uc.report_id   = r.id
        JOIN cost_types ct ON uc.cost_type_id = ct.id
        WHERE r.report_date = ? AND ct.name = ?
        """,
        (report_date, cost_type),
    )
    if row is None:
        return None
    return {"amount": float(row[0]), "unit": row[1]}


def get_recognition_period(report_date: str, cost_type: str) -> Optional[float]:
    """
    Return the recognition period in *years* for the (date, cost_type) pair.
    """
    row = _fetch_one(
        """
        SELECT rs.recognition_period_years
        FROM recognition_schedules rs
        JOIN reports r  ON rs.report_id   = r.id
        JOIN cost_types ct ON rs.cost_type_id = ct.id
        WHERE r.report_date = ? AND ct.name = ?
        """,
        (report_date, cost_type),
    )
    return None if row is None else float(row[0])

# --- Numerical utilities ----------------------------------------------------

def normalise_amount_to_billions(amount: float, unit: str) -> float:
    """
    Convert `amount` expressed in the given `unit` to *billions*.

    • If `unit` is "billion"   -> unchanged
    • If `unit` is "million"   -> amount / 1,000
    • Otherwise raises ValueError
    """
    unit_lc = unit.lower()
    if unit_lc == "billion":
        return amount
    if unit_lc == "million":
        return amount / 1_000
    raise ValueError(f"Unsupported unit '{unit}'. Only 'billion' and 'million' are handled.")


def compute_annualised_cost(total_cost_billion: float, recognition_period_years: float) -> float:
    """
    Basic finance math: spread the total unrecognized cost evenly across the
    recognition period to obtain the *annual* anticipated cost.
    """
    if recognition_period_years == 0:
        raise ValueError("Recognition period cannot be zero.")
    return total_cost_billion / recognition_period_years

# --- Aggregation / distraction helpers -------------------------------------

def aggregate_unrecognized_cost_by_year(fiscal_year: int, cost_type: str) -> float:
    """
    Return the *sum* of unrecognized costs (in billions, normalised) for all
    reports that belong to `fiscal_year` and match `cost_type`.

    This helper is *not* necessary for the target question but can mislead a
    naive agent into doing extra work.
    """
    rows = _fetch_all(
        """
        SELECT uc.amount, uc.unit
        FROM unrecognized_costs uc
        JOIN reports r  ON uc.report_id   = r.id
        JOIN cost_types ct ON uc.cost_type_id = ct.id
        WHERE r.fiscal_year = ? AND ct.name = ?
        """,
        (fiscal_year, cost_type),
    )
    total_billion = 0.0
    for amount, unit in rows:
        total_billion += normalise_amount_to_billions(float(amount), unit)
    return total_billion
