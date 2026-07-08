import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

"""
This module supplies a richer set of tools that operate on the *augmented* synthetic_finance.db
produced by synthetic_db_generator_augmented.py.  The intent is to force an agent to take
multiple hops – assembling a fiscal-year’s total accumulated OCI from its individual component
rows – before it can derive the needed percentage change.  A handful of extra, distracting tools
unrelated to the target question are also provided.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run synthetic_db_generator_augmented.py first."
        )


def _fetchall(query: str, params: Tuple = ()) -> list:
    _ensure_db()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
#  Useful OCI–related tools (needed for correct plan)
# ---------------------------------------------------------------------------

def list_oci_components_for_year(fiscal_year: int) -> List[str]:
    """Return the list of available accumulated-OCI components for the given fiscal year."""
    rows = _fetchall(
        """
        SELECT DISTINCT component FROM oci_components
        WHERE fiscal_year = ?
        ORDER BY component
        """,
        (fiscal_year,),
    )
    return [r[0] for r in rows]


def get_component_oci_value(fiscal_year: int, component: str) -> float:
    """Fetch the accumulated OCI figure for *one* component of a year."""
    rows = _fetchall(
        """
        SELECT value FROM oci_components
        WHERE fiscal_year = ? AND component = ?
        LIMIT 1
        """,
        (fiscal_year, component),
    )
    if not rows:
        raise ValueError(
            f"No OCI entry found for fiscal_year={fiscal_year}, component='{component}'."
        )
    return float(rows[0][0])


def compute_total_oci_for_year(fiscal_year: int) -> float:
    """Sum all accumulated-OCI components for a fiscal year and return the total."""
    rows = _fetchall(
        """
        SELECT value FROM oci_components
        WHERE fiscal_year = ?
        """,
        (fiscal_year,),
    )
    if not rows:
        raise ValueError(f"No OCI data found for fiscal year {fiscal_year}.")
    return sum(r[0] for r in rows)


def compute_difference(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Utility: arithmetic difference (new ‑ old)."""
    return new_value - old_value


def compute_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> str:
    """Return percentage change formatted as whole-number percentage string."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change – old_value is zero.")
    pct = (new_value - old_value) / abs(old_value) * 100.0
    return f"{round(pct)}%"

# ---------------------------------------------------------------------------
#  Distraction / supplementary tools (not required for the answer)
# ---------------------------------------------------------------------------

def list_revenue_regions() -> List[str]:
    """Return all distinct geographic regions present in the *revenues* table (distractor)."""
    rows = _fetchall("SELECT DISTINCT region FROM revenues ORDER BY region")
    return [r[0] for r in rows]


def get_revenue_for_region(fiscal_year: int, region: str) -> float:
    """Fetch revenue for a (year, region) combination – unrelated to target task."""
    rows = _fetchall(
        """SELECT revenue FROM revenues WHERE fiscal_year = ? AND region = ?""",
        (fiscal_year, region),
    )
    if not rows:
        raise ValueError("No revenue data for that (year, region) pair.")
    return float(rows[0][0])