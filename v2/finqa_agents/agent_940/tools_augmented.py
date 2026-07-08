import os
import sqlite3
from typing import List, Dict, Tuple, Optional

"""
A richer collection of abstractions ("tools") built on top of the *augmented*
synthetic finance database.  Nothing here exposes raw SQL to the outside –
each helper performs a clearly-scoped query or calculation.  An LLM agent is
expected to chain several of these primitives together to reach the final
answer.
"""

# ---------------------------------------------------------------------------
# Internal helper – obtain a *new* connection on every call.
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a live SQLite connection to the synthetic DB.

    The database path can be overridden via the environment variable
    SYNTHETIC_FINANCE_DB.  This mirrors the convention used in the non-augmented
    tool set so that external harnesses only have to set the variable once.
    """
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# EQUITY-PLAN TOOLS (core for solving the task)
# ---------------------------------------------------------------------------

def list_equity_plan_categories() -> List[str]:
    """Return the *names* of every equity-plan category in the system."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT plan_category FROM equity_plan_categories;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def find_plan_ids_by_keyword(keyword: str) -> List[int]:
    """Return plan_id values whose *category name* contains the given keyword.

    The search is performed case-insensitively and allows partial matches.  The
    function can return multiple IDs – the caller decides which one is
    relevant.
    """
    like_expr = f"%{keyword.lower()}%"
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT plan_id
            FROM   equity_plan_categories
            WHERE  lower(plan_category) LIKE ?;
            """,
            (like_expr,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metrics_for_plan(plan_id: int) -> Dict[str, float]:
    """Return *all* metric name/value pairs for a given plan_id as a dict."""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT metric, value
            FROM   equity_plan_metrics
            WHERE  plan_id = ?;
            """,
            (plan_id,),
        )
        rows = cur.fetchall()
    return {metric: value for metric, value in rows}


def get_metric_value(plan_id: int, metric: str) -> Optional[float]:
    """Fetch a *single* metric value (e.g. "issued" or "remaining").

    Returns None if the metric does not exist for the plan.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM   equity_plan_metrics
            WHERE  plan_id = ? AND metric = ?;
            """,
            (plan_id, metric),
        )
        row = cur.fetchone()
    return None if row is None else row[0]


def compute_issued_portion(issued: float, remaining: float) -> str:
    """Calculate issued / (issued + remaining) as a percentage string.

    The result is rounded to a single decimal place and suffixed with "%".
    """
    total = issued + remaining
    if total == 0:
        return "0.0%"
    pct = round((issued / total) * 100, 1)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# DISTRACTOR TOOLS (not necessary for the correct answer but available)
# ---------------------------------------------------------------------------

def get_average_stock_price(start_date: str, end_date: str) -> float:
    """Return the average closing price between two ISO dates (YYYY-MM-DD).

    This pulls data from the *stock_prices* table and is irrelevant to the
    equity-plan calculation but may tempt an unwary agent.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT avg(close)
            FROM   stock_prices
            WHERE  trade_date BETWEEN ? AND ?;
            """,
            (start_date, end_date),
        )
        (avg_price,) = cur.fetchone()
    # Guard against NULL (no rows)
    return 0.0 if avg_price is None else round(avg_price, 2)


def list_executives() -> List[Tuple[str, float]]:
    """Return a list of (executive_name, total_comp) tuples.

    Drawn from the *executive_compensation* table – purely a red herring for
    the main task.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT exec_name, total_comp FROM executive_compensation;"
        )
        rows = cur.fetchall()
    return [(name, comp) for name, comp in rows]
