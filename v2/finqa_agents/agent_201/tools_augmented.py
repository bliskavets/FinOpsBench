import sqlite3
from typing import List, Tuple, Union

"""
High-level toolset built on top of the *augmented* synthetic_finance.db.

Each helper is intentionally limited in scope so that an agent must chain
multiple calls (multi-hop) to arrive at the final answer.

All monetary figures are stored/returned in millions of USD unless stated
otherwise.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level DB helpers (internal, not exposed via __all__)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility wrapper to execute *query* and fetch all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def fetch_company_id_by_name(name: str) -> Union[int, None]:
    """Return the primary-key company_id that matches *name* (case-insensitive)."""
    rows = _run_query("SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?);", (name,))
    return rows[0][0] if rows else None


def fetch_baseline_net_revenue(company_id: int, year: int) -> Union[float, None]:
    """Retrieve baseline net-revenue value for *company_id*/*year*."""
    rows = _run_query(
        """SELECT baseline FROM yearly_net_revenue_baseline
            WHERE company_id = ? AND year = ?;""",
        (company_id, year),
    )
    return rows[0][0] if rows else None


def fetch_revenue_adjustments(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return a list of (label, amount) for all revenue adjustments in the year."""
    rows = _run_query(
        """SELECT label, amount FROM revenue_adjustments
           WHERE company_id = ? AND year = ?;""",
        (company_id, year),
    )
    return [(label, amount) for label, amount in rows]


def sum_amounts(amounts: List[float]) -> float:
    """Utility to sum a list of numeric values (returns 0.0 on empty list)."""
    return float(sum(amounts)) if amounts else 0.0


def compute_percentage_change(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute percent change between *old_value* and *new_value* rounded to *precision*."""
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change.")
    pct = (new_value - old_value) / old_value * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

# ---------------------------------------------------------------------------
# Convenience / distractor tool (non-essential for the main answer)
# ---------------------------------------------------------------------------

def fetch_supplementary_metric(company_id: int, year: int, metric_name: str) -> Union[float, None]:
    """Return value of an arbitrary supplementary metric (for distraction)."""
    rows = _run_query(
        """SELECT metric_value FROM supplementary_metrics
           WHERE company_id = ? AND year = ? AND LOWER(metric_name) = LOWER(?);""",
        (company_id, year, metric_name),
    )
    return rows[0][0] if rows else None

__all__ = [
    "fetch_company_id_by_name",
    "fetch_baseline_net_revenue",
    "fetch_revenue_adjustments",
    "sum_amounts",
    "compute_percentage_change",
    "fetch_supplementary_metric",
]