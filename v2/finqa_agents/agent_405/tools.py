"""
Tools for querying floor space data from the synthetic_finance.db database.
Each function encapsulates a very narrow, well-described capability so that an
agent must compose several of them (multi-hop reasoning) to arrive at the
final answer.

NOTE:  None of the tools expose raw SQL capabilities.  They only return the
specific pieces of information described in their doc-strings.
"""

import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"


def _fetch_column(metric: str, exclude_total: bool = True) -> Dict[str, float]:
    """Internal helper that returns {segment: metric_value}."""
    valid_cols = {"owned", "leased", "government_owned", "total"}
    if metric not in valid_cols:
        raise ValueError(f"Unsupported metric: {metric}")

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        if exclude_total:
            cur.execute(
                f"SELECT segment, {metric} FROM floor_space WHERE segment <> 'total'"
            )
        else:
            cur.execute(f"SELECT segment, {metric} FROM floor_space")
        return {segment: value for segment, value in cur.fetchall()}


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return a list of all business segments (excludes the aggregate 'total' row)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT segment FROM floor_space WHERE segment <> 'total'")
        return [row[0] for row in cur.fetchall()]


def get_leased_floor_space_by_segment() -> Dict[str, float]:
    """Return the amount of leased floor space (in millions of sq ft) for every segment."""
    return _fetch_column("leased")


def get_total_floor_space_by_segment() -> Dict[str, float]:
    """Return the total floor space (in millions of sq ft) for every segment."""
    return _fetch_column("total")


def aggregate_sum(values: List[float]) -> float:
    """Utility tool: compute the sum of a list of numeric values."""
    return float(sum(values))


def compute_percentage(numerator: float, denominator: float, rounded: bool = True) -> float:
    """Compute numerator / denominator as a percentage.

    By default, rounds to the nearest whole number because the 10-K uses whole
    percent figures.  Set `rounded=False` for the precise value.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100
    return round(pct) if rounded else pct
