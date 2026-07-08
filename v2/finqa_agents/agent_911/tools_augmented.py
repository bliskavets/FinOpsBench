"""
Extended set of tools for the augmented synthetic environment.
These tools sit on top of the richer database created by
`synthetic_db_generator_augmented.py`.

Design philosophy
=================
1.  Force the agent to first resolve *what* metric to query
    (via the `metrics` dimension table) and then pull the
    actual numeric figure from the *fact* table.
2.  Provide several generic helpers and a handful of misleading /
    irrelevant tools so that a naïve strategy might take a longer
    path or fall into dead-ends.
3.  Keep each callable small and single-purpose so that the agent
    must chain multiple calls (≥2 hops) to reach the answer.
"""

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # location produced by the augmented generator

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a public tool)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only query against the SQLite database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_metric_names() -> List[str]:
    """Return all metric names that exist in the `metrics` table (sorted)."""
    rows = _query_db("SELECT metric_name FROM metrics ORDER BY metric_name")
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Resolve *metric_name* to its corresponding surrogate key (*metric_id*).

    Raises
    ------
    ValueError
        If the supplied metric name does not exist in the database.
    """
    rows = _query_db(
        "SELECT metric_id FROM metrics WHERE metric_name = ?",
        (metric_name,),
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return rows[0][0]


def list_years_for_metric(metric_name: str, unit: Optional[str] = None) -> List[int]:
    """Return fiscal years for which *metric_name* has data in the yearly table.

    If *unit* is provided (e.g., "million"), only rows with that *unit*
    are considered.
    """
    metric_id = get_metric_id(metric_name)
    if unit is None:
        rows = _query_db(
            """
            SELECT DISTINCT year FROM valuation_allowances_yearly
            WHERE metric_id = ?
            ORDER BY year
            """,
            (metric_id,),
        )
    else:
        rows = _query_db(
            """
            SELECT DISTINCT year FROM valuation_allowances_yearly
            WHERE metric_id = ? AND unit = ?
            ORDER BY year
            """,
            (metric_id, unit),
        )
    return [r[0] for r in rows]


def get_yearly_metric_amount(year: int, metric_name: str, unit: str = "million") -> float:
    """Return the numeric *amount* for (*year*, *metric_name*) from the yearly table.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2016).
    metric_name : str
        The metric to fetch, e.g., "balance_end".
    unit : str, default "million"
        Unit of measure expected. The function will filter by this value so
        that rows stored in other units ("thousand", etc.) are ignored.
    """
    metric_id = get_metric_id(metric_name)
    rows = _query_db(
        """
        SELECT amount FROM valuation_allowances_yearly
        WHERE year = ? AND metric_id = ? AND unit = ?
        """,
        (year, metric_id, unit),
    )
    if not rows:
        raise ValueError(
            f"No record found for year {year}, metric '{metric_name}', unit '{unit}'."
        )
    return rows[0][0]


def calculate_percentage_change(initial_value: float, final_value: float, decimals: int = 2) -> float:
    """Compute percentage change rounded to *decimals* decimal places."""
    if initial_value == 0:
        raise ValueError("Cannot compute percentage change with an initial value of 0.")
    pct = (final_value - initial_value) / initial_value * 100
    return round(pct, decimals)

# ---------------------------- Distractor tools -----------------------------


def get_quarterly_metric_amount(year: int, quarter: int, metric_name: str, unit: str = "million") -> float:
    """Return quarterly value for completeness (not required for the task)."""
    metric_id = get_metric_id(metric_name)
    rows = _query_db(
        """
        SELECT amount FROM valuation_allowances_quarterly
        WHERE year = ? AND quarter = ? AND metric_id = ? AND unit = ?
        """,
        (year, quarter, metric_id, unit),
    )
    if not rows:
        raise ValueError(
            f"No quarterly data found for Y{year} Q{quarter} metric '{metric_name}'."
        )
    return rows[0][0]


def list_acquisitions() -> List[Tuple[str, str, float]]:
    """Return a list of (target_name, closing_date, purchase_price) for all acquisitions.
    This information is irrelevant to the percentage-change question and is
    provided as a potential red-herring.
    """
    rows = _query_db(
        "SELECT target_name, closing_date, purchase_price FROM acquisitions ORDER BY closing_date"
    )
    return rows

# ---------------------------------------------------------------------------
# Exports (for smol-agents discovery)
# ---------------------------------------------------------------------------

__all__ = [
    "list_metric_names",
    "get_metric_id",
    "list_years_for_metric",
    "get_yearly_metric_amount",
    "calculate_percentage_change",
    # distractors
    "get_quarterly_metric_amount",
    "list_acquisitions",
]