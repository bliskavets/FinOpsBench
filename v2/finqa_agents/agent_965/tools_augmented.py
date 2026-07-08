import sqlite3
from typing import List, Optional

"""
Extended tool-set that operates on the augmented synthetic_finance.db created
by synthetic_db_generator_augmented.py.

The aim of this module is **not** to expose raw SQL access but to offer a set
of narrowly-scoped helper functions that an LLM agent can chain together to
solve equity-plan–related questions.  Some utilities are strictly necessary
for the reference question, while a few extra (decoy) tools are provided to
increase the branching factor of the reasoning space.

Schema recap (for internal reference only – *not* revealed to the agent):
-----------------------------------------------------------------------
plans(plan_id, plan_name, approval_type, inception_dt)
metrics_catalogue(metric_code, description)
plan_metrics(metric_id, plan_id, metric_code, fiscal_year)
metric_values(metric_id, numeric_val)

The values we ultimately need live under metric_code ∈ {"NUM_ISSUED",
"NUM_REMAINING"} for the fiscal year 2018 and for the equity plan that is
approved by "security_holders".
"""

DB_PATH = "synthetic_finance.db"  # default relative path

# ---------------------------------------------------------------------------
# Internal helper – read-only connection (NOT exported as a tool)
# ---------------------------------------------------------------------------

def _connect():
    """Return a *read-only* SQLite connection (URI mode)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 – Retrieve plans by approval type
# ---------------------------------------------------------------------------

def get_plan_ids_by_approval(approval_type: str) -> List[int]:
    """Return a list of plan_ids whose *approval_type* matches the argument.

    Matching is performed case-insensitively and requires exact equality after
    normalisation (e.g. "security_holders").
    """
    q = """
        SELECT plan_id FROM plans
        WHERE LOWER(approval_type) = LOWER(?)
    """
    with _connect() as conn:
        rows = conn.execute(q, (approval_type,)).fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2 – Fetch plan name (nice for agents to inspect)
# ---------------------------------------------------------------------------

def get_plan_name(plan_id: int) -> Optional[str]:
    """Return human-readable plan_name for *plan_id* or None if missing."""
    q = "SELECT plan_name FROM plans WHERE plan_id = ?"
    with _connect() as conn:
        row = conn.execute(q, (plan_id,)).fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# TOOL 3 – Obtain *specific* metric value for a plan, fiscal year & code
# ---------------------------------------------------------------------------

def _get_metric(plan_id: int, metric_code: str, fiscal_year: int) -> Optional[float]:
    """Internal helper (NOT exported)."""
    q = """
        SELECT mv.numeric_val
        FROM metric_values mv
        JOIN plan_metrics pm ON mv.metric_id = pm.metric_id
        WHERE pm.plan_id = ?
          AND pm.metric_code = ?
          AND pm.fiscal_year = ?
    """
    with _connect() as conn:
        row = conn.execute(q, (plan_id, metric_code, fiscal_year)).fetchone()
    return None if row is None else row[0]


def get_number_issued(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return the number of securities issued (column a) for the given plan.

    Returns None if the metric is unavailable.
    """
    val = _get_metric(plan_id, "NUM_ISSUED", fiscal_year)
    return None if val is None else int(val)


def get_number_remaining(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return the number of securities remaining available (column c)."""
    val = _get_metric(plan_id, "NUM_REMAINING", fiscal_year)
    return None if val is None else int(val)


# ---------------------------------------------------------------------------
# TOOL 4 – Convenience: list all metric codes available for a plan & year
# ---------------------------------------------------------------------------

def list_metric_codes(plan_id: int, fiscal_year: int) -> List[str]:
    """Return all metric codes stored for *plan_id* @ *fiscal_year*."""
    q = """
        SELECT metric_code
        FROM plan_metrics
        WHERE plan_id = ? AND fiscal_year = ?
    """
    with _connect() as conn:
        rows = conn.execute(q, (plan_id, fiscal_year)).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# TOOL 5 – Compute remaining-portion percentage (needed for final answer)
# ---------------------------------------------------------------------------

def compute_remaining_portion(number_issued: int, number_remaining: int) -> str:
    """Return formatted percentage of *remaining* relative to total.*"""
    tot = number_issued + number_remaining
    if tot == 0:
        raise ZeroDivisionError("Total securities cannot be zero")
    pct = number_remaining / tot * 100
    return f"{pct:.1f}%"


# ---------------------------------------------------------------------------
# DECOY TOOLS (increase search space – not required for the correct answer)
# ---------------------------------------------------------------------------

def get_number_cancelled(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return count of cancelled grants (decoy)."""
    val = _get_metric(plan_id, "NUM_CANCELLED", fiscal_year)
    return None if val is None else int(val)


def get_number_exercised(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return count of exercised securities (decoy)."""
    val = _get_metric(plan_id, "NUM_EXERCISED", fiscal_year)
    return None if val is None else int(val)


# When importing via `from tools_augmented import *`, only expose *actual* tools
__all__ = [
    "get_plan_ids_by_approval",
    "get_plan_name",
    "get_number_issued",
    "get_number_remaining",
    "list_metric_codes",
    "compute_remaining_portion",
    # Decoys
    "get_number_cancelled",
    "get_number_exercised",
]