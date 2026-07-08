"""tools_augmented.py

Augmented tool-set that sits on top of the *augmented* synthetic_finance.db
produced by ``synthetic_db_generator_augmented.py``.

Goals when designing the tools:
1.  Maintain at least a two-hop (ideally ≥3-hop) reasoning chain for the
    target question.
2.  Introduce alternative / distractor tools so an agent must decide which
    sequence is useful.
3.  Continue to **hide** all SQL details from the agent; each tool is a
    narrowly-scoped, documented Python function.

Key entities the agent ultimately needs:
 ‑ Plan name  → Plan ID  → Expected Returns  → Absolute Difference.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _connect(db_path: Optional[Path] = None):
    """Return a context-managed sqlite3.Connection to the augmented DB."""
    path = Path(db_path) if db_path else _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{path}'. Did you run the generator?"
        )
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Public tools to be exposed to the agent
# ---------------------------------------------------------------------------

def list_all_retirement_plans(*, db_path: Optional[str] = None) -> List[str]:
    """Return a list of **all** plan names present in the system.

    The result purposely contains plans that are *irrelevant* to the final
    answer (e.g. medical plans) so the agent must pick the correct one.
    """
    with _connect(Path(db_path) if db_path else None) as conn:
        cur = conn.cursor()
        cur.execute("SELECT plan_name FROM plans ORDER BY plan_id;")
        names = [row[0] for row in cur.fetchall()]
    return names


def get_plan_id_by_name(plan_name: str, *, db_path: Optional[str] = None) -> int:
    """Translate a human-readable *plan_name* into its internal integer ID.

    Raises
    ------
    ValueError
        If the supplied name does not match any known plan.
    """
    with _connect(Path(db_path) if db_path else None) as conn:
        cur = conn.cursor()
        cur.execute("SELECT plan_id FROM plans WHERE plan_name = ?;", (plan_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No plan found with name '{plan_name}'.")
    return int(row[0])


def get_expected_return_on_plan_assets(plan_id: int, year: int, *, db_path: Optional[str] = None) -> int:
    """Return the expected return (in millions) for *plan_id* and *year*.

    Parameters
    ----------
    plan_id : int
        The internal identifier obtained via ``get_plan_id_by_name``.
    year : int
        Fiscal year of interest.
    """
    with _connect(Path(db_path) if db_path else None) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT expected_return
              FROM plan_assets_expected_returns
             WHERE plan_id = ? AND fiscal_year = ?;
            """,
            (plan_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No expected-return data for plan_id={plan_id} in year {year}."
        )
    return int(row[0])


def compute_absolute_difference(value_a: int, value_b: int) -> int:
    """Return |value_a − value_b| as an integer."""
    return abs(value_a - value_b)


# ---------------------------------------------------------------------------
# Convenience (optional) – still exposed to the agent
# ---------------------------------------------------------------------------

def get_primary_us_pension_plan_name() -> str:
    """Return the canonical name of the primary U.S. pension plan.

    This helper makes life *slightly* easier but still requires the agent to
    convert the name → id → values → difference, preserving multi-hop logic.
    """
    return "Primary U.S. Pension Plan"