import sqlite3
from typing import List, Dict, Union

"""
High-level tool abstractions built on top of the augmented synthetic_finance.db schema.
All SQL logic is encapsulated so that agents operate only with meaningful business
concepts (segment, metric) and simple IDs.  Several helper tools that are *not*
needed to reach the answer are also exposed to increase the search space and
make the environment harder.
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent (no docstring, prefixed with _)
# ---------------------------------------------------------------------------

def _fetchone(sql: str, params: tuple):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetchall(sql: str, params: tuple = ()):  # pragma: no cover
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------


def list_available_segments() -> List[str]:
    """Return a list with the names of all business segments stored in the DB."""
    rows = _fetchall("SELECT name FROM segments", ())
    return [r[0] for r in rows]


def list_metric_names() -> List[str]:
    """Return all metric names that exist (noise helper)."""
    rows = _fetchall("SELECT name FROM metrics", ())
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Return the numeric ID of a business segment given its exact name.

    Example:
        >>> get_segment_id("Investing & Lending")  # -> 1 (deterministic)
    """
    row = _fetchone("SELECT id FROM segments WHERE name = ?", (segment_name,))
    if row is None:
        raise ValueError(f"Unknown segment '{segment_name}'.")
    return row[0]


def get_metric_id(metric_name: str) -> int:
    """Return the numeric ID of a metric (e.g., 'equity securities')."""
    row = _fetchone("SELECT id FROM metrics WHERE name = ?", (metric_name,))
    if row is None:
        raise ValueError(f"Unknown metric '{metric_name}'.")
    return row[0]


def get_financial_metric_value(segment_id: int, metric_id: int, year: int) -> Union[int, float]:
    """Return the stored numeric value for (segment_id, metric_id, year).

    Utilises IDs instead of free-text names, forcing multi-hop retrieval.
    """
    row = _fetchone(
        """
        SELECT value FROM segment_metrics
        WHERE segment_id = ? AND metric_id = ? AND year = ?
        """,
        (segment_id, metric_id, year),
    )
    if row is None:
        raise ValueError(
            f"No metric value found for segment_id={segment_id}, metric_id={metric_id}, year={year}."
        )
    return row[0]


def compute_percentage(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Utility math helper that converts two numbers into a percentage string.

    Args:
        numerator: Portion of interest.
        denominator: Total value.
        rounding: Number of decimal places; default 0 for whole-number percentage.

    Returns:
        String formatted like '67%' or '67.2%' depending on rounding.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    pct = (numerator / denominator) * 100
    if rounding == 0:
        pct_str = f"{round(pct)}%"
    else:
        pct_str = f"{pct:.{rounding}f}%"
    return pct_str


# ---------------------------- Distractor helpers ---------------------------


def get_top_metrics_by_value(segment_name: str, year: int, top_n: int = 3) -> Dict[str, float]:
    """Return the `top_n` metrics with highest reported values for a segment/year.

    This tool is irrelevant for the target question, provided to increase search
    space and potential confusion.
    """
    seg_id = get_segment_id(segment_name)
    rows = _fetchall(
        """
        SELECT m.name, sm.value
        FROM segment_metrics sm
        JOIN metrics m ON sm.metric_id = m.id
        WHERE sm.segment_id = ? AND sm.year = ?
        ORDER BY sm.value DESC
        LIMIT ?
        """,
        (seg_id, year, top_n),
    )
    return {name: val for name, val in rows}
