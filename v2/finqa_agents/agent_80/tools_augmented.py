import sqlite3
from typing import List, Tuple, Optional

"""
A richer toolset built on top of the *augmented* synthetic_finance.db created
in step-5.  The goal is to give an autonomous agent several composable
utilities – only a subset of which are essential to ultimately answer the
question, yet all of which look plausibly useful.

Important design choices:
•  The critical path requires *at least* two hops:
   1) resolve a human friendly name / alias (e.g. "mrrp") to the internal
      plan_id;  
   2) obtain the numeric obligations for 2011 & 2012 and compute their
      percentage change.

•  Additional tools (contributions, lease data, etc.) are provided as
   decoys so that naïve exploration is more difficult.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper – ALWAYS opens a fresh read-only connection (stateless)
# ---------------------------------------------------------------------------

def _query(sql: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PLAN DISCOVERY & RESOLUTION TOOLS
# ---------------------------------------------------------------------------

def list_all_plans() -> List[Tuple[int, str]]:
    """Return a list of (plan_id, canonical_name) for every plan in the DB."""
    rows = _query("SELECT plan_id, canonical_name FROM plans ORDER BY plan_id")
    return [(int(pid), name) for pid, name in rows]


def list_plan_aliases(plan_id: int) -> List[str]:
    """List all known aliases for a given plan_id."""
    rows = _query("SELECT alias FROM plan_aliases WHERE plan_id = ? ORDER BY alias", (plan_id,))
    return [r[0] for r in rows]


def resolve_plan_alias(alias: str) -> Optional[int]:
    """Map a user-facing alias (case-insensitive) to an internal plan_id.

    Returns None if the alias is unknown.
    """
    rows = _query(
        "SELECT plan_id FROM plan_aliases WHERE lower(alias) = ?",
        (alias.lower(),),
    )
    if rows:
        return int(rows[0][0])
    return None


def get_canonical_name(plan_id: int) -> str:
    """Fetch the canonical (official) name for a plan given its id."""
    rows = _query("SELECT canonical_name FROM plans WHERE plan_id = ?", (plan_id,))
    if not rows:
        raise ValueError(f"Unknown plan_id {plan_id}.")
    return rows[0][0]


def get_plan_type(plan_id: int) -> str:
    """Return the plan_type (e.g. pension, savings) for the specified plan."""
    rows = _query("SELECT plan_type FROM plans WHERE plan_id = ?", (plan_id,))
    if not rows:
        raise ValueError(f"Unknown plan_id {plan_id}.")
    return rows[0][0]

# ---------------------------------------------------------------------------
# OBLIGATION-RELATED TOOLS (ESSENTIAL FOR THE CORRECT ANSWER)
# ---------------------------------------------------------------------------

def list_obligation_years(plan_id: int) -> List[int]:
    """Return all fiscal years for which obligation amounts exist for the plan."""
    rows = _query(
        "SELECT fiscal_year FROM obligations WHERE plan_id = ? ORDER BY fiscal_year",
        (plan_id,),
    )
    return [int(r[0]) for r in rows]


def get_obligation_amount(plan_id: int, year: int) -> float:
    """Retrieve the obligation amount (in millions) for a given plan & year."""
    rows = _query(
        "SELECT amount_millions FROM obligations WHERE plan_id = ? AND fiscal_year = ?",
        (plan_id, year),
    )
    if not rows:
        raise ValueError(f"No obligation record for plan_id={plan_id} in {year}.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# CONTRIBUTIONS – *noise* utilities
# ---------------------------------------------------------------------------

def get_contribution_amount(plan_id: int, year: int) -> float:
    """Return contribution amount (irrelevant to the target question)."""
    rows = _query(
        "SELECT contribution_millions FROM contributions WHERE plan_id = ? AND fiscal_year = ?",
        (plan_id, year),
    )
    if not rows:
        raise ValueError("No contribution data for that plan & year.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# LEASE INFORMATION – more decoys
# ---------------------------------------------------------------------------

def list_lease_locations() -> List[str]:
    """Return all lease locations recorded in the DB."""
    rows = _query("SELECT location FROM lease_commitments ORDER BY lease_id")
    return [r[0] for r in rows]


def get_annual_rent(location: str) -> float:
    """Return the annual rent (in millions) for a given lease location."""
    rows = _query(
        "SELECT annual_rent_millions FROM lease_commitments WHERE lower(location) = ?",
        (location.lower(),),
    )
    if not rows:
        raise ValueError("Unknown lease location.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# GENERIC UTILITY – PERCENTAGE CHANGE (re-exported for convenience)
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, precision: int = 1) -> str:
    """Return formatted percentage change string with the requested precision."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.{precision}f}%"