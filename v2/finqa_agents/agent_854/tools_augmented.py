"""tools_augmented.py – Public toolset for the *augmented* synthetic
finance DB.

The augmented schema is a little richer than before:

    plans(plan_id PK, plan_name, inception_year, plan_category)
    share_metrics(metric_id PK, plan_id FK, metric_type, shares, as_of_date)
    plan_aliases(alias_id PK, plan_id FK, alias)              ← distraction

The question we ultimately need to answer is:

    "what portion of the total shares subject to outstanding awards is under
     the 2004 stock incentive plan?"  (Filed answer: 29.9 %, which—in the raw
     data—corresponds to *2009* plan.)

No direct SQL access is exposed; instead the agent must compose the tools
below.  Some tools are super-fluous (noise) so the agent needs to figure out
which sequence solves the task.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple

_DB_PATH = "synthetic_finance.db"  # generator guarantees the path

###############################################################################
#                             ── internal helpers ──                         #
###############################################################################

def _run_query(query: str, params: Tuple | None = None):
    """Internal: execute *read-only* query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params or ())
    rows = cur.fetchall()
    conn.close()
    return rows


def _iso_to_dt(iso: str) -> datetime:
    return datetime.strptime(iso, "%Y-%m-%d")

###############################################################################
#                               ──  PUBLIC TOOLS  ──                         #
###############################################################################

# NOTE: Every public function below is meant to be a *tool* the agent can
# invoke.  Keep signatures simple so that generic tool-calling frameworks can
# pick them up.

# ---------------------------------------------------------------------------
# 1. Discovery helpers
# ---------------------------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return the canonical names of every incentive plan on record."""
    rows = _run_query("SELECT plan_name FROM plans ORDER BY plan_name")
    return [r[0] for r in rows]


def get_plan_id(plan_name: str) -> Optional[int]:
    """Translate *plan_name* → internal numeric plan_id (None if unknown)."""
    rows = _run_query("SELECT plan_id FROM plans WHERE plan_name = ?", (plan_name,))
    return rows[0][0] if rows else None


def get_plan_aliases(plan_name: str) -> List[str]:
    """Return any aliases stored for *plan_name*.  (Usually not needed.)"""
    pid = get_plan_id(plan_name)
    if pid is None:
        return []
    rows = _run_query("SELECT alias FROM plan_aliases WHERE plan_id = ?", (pid,))
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# 2. Metric-level accessors (these are the core utilities)                    
# ---------------------------------------------------------------------------

def get_share_metric(plan_id: int, metric_type: str, as_of_date: str) -> Optional[int]:
    """Return the value of *metric_type* (e.g. "outstanding", "available") for
    *plan_id* **as of the specific ISO date**.  Returns None when missing.
    """
    rows = _run_query(
        """
        SELECT shares
        FROM   share_metrics
        WHERE  plan_id = ? AND metric_type = ? AND as_of_date = ?
        """,
        (plan_id, metric_type, as_of_date),
    )
    return rows[0][0] if rows and rows[0][0] is not None else None


def get_latest_share_metric(plan_id: int, metric_type: str) -> Optional[int]:
    """Return the most recent non-NULL *metric_type* value for the given plan.
    We consider the chronologically last entry present in *share_metrics*.
    """
    rows = _run_query(
        """
        SELECT shares, as_of_date
        FROM   share_metrics
        WHERE  plan_id     = ?
          AND  metric_type = ?
          AND  shares IS NOT NULL
        ORDER BY as_of_date DESC
        LIMIT 1
        """,
        (plan_id, metric_type),
    )
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# 3. Aggregate helpers                                                        
# ---------------------------------------------------------------------------

def get_total_shares(metric_type: str, as_of_date: str) -> int:
    """Sum *metric_type* shares **across all plans** for the specified date.
    Plans with NULL for that date are treated as 0.
    """
    rows = _run_query(
        """
        SELECT COALESCE(SUM(shares), 0)
        FROM   share_metrics
        WHERE  metric_type = ?
          AND  as_of_date  = ?
        """,
        (metric_type, as_of_date),
    )
    return rows[0][0] if rows else 0


# ---------------------------------------------------------------------------
# 4. Convenience wrappers (optional, slightly higher level)                   
# ---------------------------------------------------------------------------

def get_latest_outstanding_shares(plan_name: str) -> Optional[int]:
    """Return latest *outstanding* share count for a plan given its name.
    This is a thin wrapper around *get_plan_id* + *get_latest_share_metric*.
    """
    pid = get_plan_id(plan_name)
    if pid is None:
        return None
    return get_latest_share_metric(pid, "outstanding")


# ---------------------------------------------------------------------------
# 5. Distraction utilities (do NOT help solve the current task)               
# ---------------------------------------------------------------------------

def list_phantom_share_plans() -> List[str]:
    """Return names of any plans whose *plan_category* is 'phantom'.  Harmless
    fun fact – unrelated to the percentage computation for equity plans.
    """
    rows = _run_query("SELECT plan_name FROM plans WHERE plan_category = 'phantom'")
    return [r[0] for r in rows]


def get_inception_year(plan_name: str) -> Optional[int]:
    """Return inception year for trivia purposes (not needed for math)."""
    rows = _run_query("SELECT inception_year FROM plans WHERE plan_name = ?", (plan_name,))
    return rows[0][0] if rows else None
