"""tools_augmented.py
---------------------------------
Extended toolset operating on the *augmented* synthetic finance database
created by ``synthetic_db_generator_augmented.py``.

All helper abstractions are intentionally kept at a *higher* level than a raw
SQL query so that an agent must compose several tool calls to ultimately
arrive at the requested answer.

Key ideas
~~~~~~~~~
1.  **Two-hop retrieval** for the numbers that matter. An agent first fetches
    *all* financial line-items for a given (year, category) pair, then pulls
    a particular metric out of that dictionary.
2.  A handful of *distractor* tools expose unrelated tables so that the tool
    space looks richer and makes deliberation harder.
3.  Pure-Python helpers (percentage change, rounding, formatting) are bundled
    as tools rather than utilities, forcing the agent to chain them.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Union

# ---------------------------------------------------------------------------
#                           Internal DB helper                               
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"


def _open_conn(db_path: str = _DB_PATH):
    """Open a *read-only* SQLite connection."""
    # immutable=1 enforces read-only; uri=True required for query params
    return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)

# ---------------------------------------------------------------------------
#                               MAIN TOOLS                                   
# ---------------------------------------------------------------------------

def get_financial_items_for_category(year: int, category: str, *, db_path: str = _DB_PATH) -> Dict[str, float]:
    """Return **all** line-items for a given year & category as a mapping.

    Parameters
    ----------
    year : int
        Calendar year, e.g. 2012.
    category : str
        Business category such as "A&E", "Life", etc.
    db_path : str, optional
        Filepath of the SQLite database.

    Returns
    -------
    Dict[str, float]
        Mapping {line_item -> value_in_millions}.
    """
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT line_item, value_millions
              FROM financial_line_items
             WHERE year = ?
               AND category = ?
            ;
            """,
            (year, category),
        )
        rows = cur.fetchall()
        return {li: float(val) for li, val in rows}


def extract_metric(line_items: Dict[str, float], metric_name: str) -> float:
    """Given a *dict* of line-items, pull out a specific metric.
    Raises KeyError if the metric is missing.
    """
    if metric_name not in line_items:
        raise KeyError(f"Metric '{metric_name}' not found in provided line-items.")
    return line_items[metric_name]


def calculate_percentage_change(current: Union[int, float], previous: Union[int, float]) -> float:
    """Compute raw percentage change: ((current − previous) / previous) × 100."""
    current_f, previous_f = float(current), float(previous)
    if previous_f == 0:
        raise ZeroDivisionError("Previous value is zero; cannot calculate percentage change.")
    return (current_f - previous_f) / previous_f * 100.0


def round_to_half_percent(value: Union[int, float]) -> float:
    """Round a numeric percentage to the nearest 0.5 keeping one decimal."""
    return round(float(value) * 2.0) / 2.0


def format_percentage(value: Union[int, float]) -> str:
    """Format a numeric percentage with one decimal place and a trailing '%' sign."""
    return f"{float(value):.1f}%"

# ---------------------------------------------------------------------------
#                         DISTRACTOR / NOISE TOOLS                           
# ---------------------------------------------------------------------------

def list_transactions_above(amount_threshold: float, *, db_path: str = _DB_PATH) -> List[dict]:
    """Return random finance transactions whose *absolute* amount exceeds a threshold.
    This tool is totally irrelevant to the A&E reserves calculation, but an
    unaware agent might still explore it.
    """
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, tx_date, counterparty, amount_usd, description
              FROM noise_transactions
             WHERE ABS(amount_usd) > ?
            LIMIT 25;
            """,
            (float(amount_threshold),),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_policy_exposure(policy_id: int, *, db_path: str = _DB_PATH) -> dict | None:
    """Fetch a *single* policy exposure row by id. Again, not useful for the task."""
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT policy_id, inception_year, insured_sector, estimated_limit
              FROM policy_exposures
             WHERE policy_id = ?
            ;
            """,
            (policy_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))

# ---------------------------------------------------------------------------
#                              __all__                                      
# ---------------------------------------------------------------------------
__all__ = [
    "get_financial_items_for_category",
    "extract_metric",
    "calculate_percentage_change",
    "round_to_half_percent",
    "format_percentage",
    # Distractors
    "list_transactions_above",
    "get_policy_exposure",
]