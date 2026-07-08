import sqlite3
from functools import wraps
from typing import List, Tuple, Optional

"""
Augmented tool-kit that works with the richer finance database produced by
`synthetic_db_generator_augmented.py`.

Only a subset of the helpers below are *required* to compute the requested
figure (Goodwill as a % of Net Assets for the Implex acquisition) but many more
are exposed to lengthen the reasoning/search space for an autonomous agent.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Connection-handling decorator
# ---------------------------------------------------------------------------

def _with_connection(fn):
    """Open/close a sqlite connection around the wrapped function call."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            return fn(conn, *args, **kwargs)
        finally:
            conn.close()

    return wrapper


# ---------------------------------------------------------------------------
# Core tools directly (or indirectly) useful for the task
# ---------------------------------------------------------------------------

@_with_connection
def get_acquisition_id_by_target(conn: sqlite3.Connection, target_name: str) -> Optional[int]:
    """Return the acquisition_id for a given target company (case-insensitive).

    Example:
        >>> get_acquisition_id_by_target("Implex")  # -> 1
    """
    cur = conn.execute(
        """
        SELECT acquisition_id
        FROM acquisitions
        WHERE lower(target_name) = lower(?)
        """,
        (target_name,),
    )
    row = cur.fetchone()
    return None if row is None else int(row[0])


@_with_connection
def list_financial_items(conn: sqlite3.Connection, acquisition_id: int) -> List[Tuple[str, float]]:
    """Return *(item_name, amount_millions)* pairs for a specific acquisition."""
    cur = conn.execute(
        """
        SELECT item_name, amount_millions
        FROM acquisition_financials
        WHERE acquisition_id = ?
        ORDER BY item_name
        """,
        (acquisition_id,),
    )
    return [(str(name), float(val)) for name, val in cur.fetchall()]


@_with_connection
def get_item_amount(conn: sqlite3.Connection, acquisition_id: int, item_name: str) -> float:
    """Return the *amount_millions* for a given line-item inside an acquisition.

    Raises ValueError if the pair (acquisition_id, item_name) does not exist.
    """
    cur = conn.execute(
        """
        SELECT amount_millions
        FROM acquisition_financials
        WHERE acquisition_id = ? AND lower(item_name) = lower(?)
        """,
        (acquisition_id, item_name),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Item '{item_name}' not found for acquisition_id={acquisition_id}"
        )
    return float(row[0])


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Utility to compute *numerator / denominator × 100* rounded to *decimals*."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute percentage")
    return round(numerator / denominator * 100, decimals)


def prettify_percentage(value: float) -> str:
    """Return a human-readable percentage string (e.g. 39.8)."""
    return f"{value}%"


# ---------------------------------------------------------------------------
# Additional / distraction utilities (increase search space)
# ---------------------------------------------------------------------------

@_with_connection
def get_fx_rate(conn: sqlite3.Connection, ccy: str, asof_dt: str) -> Optional[float]:
    """Return the USD/CCY rate for a given date or *None* if absent."""
    cur = conn.execute(
        """SELECT usd_rate FROM fx_rates WHERE asof_dt = ? AND ccy = ?""", (asof_dt, ccy)
    )
    row = cur.fetchone()
    return None if row is None else float(row[0])


@_with_connection
def list_quarterly_eps(conn: sqlite3.Connection) -> List[Tuple[str, float]]:
    """Return all stored quarterly diluted EPS figures (fiscal_qtr, eps)."""
    cur = conn.execute("SELECT fiscal_qtr, eps_diluted FROM quarterly_eps ORDER BY fiscal_qtr DESC")
    return [(q, float(eps)) for q, eps in cur.fetchall()]


@_with_connection
def acquisition_exists(conn: sqlite3.Connection, target_name: str) -> bool:
    """Simple boolean check indicating whether a target has been acquired."""
    cur = conn.execute(
        "SELECT 1 FROM acquisitions WHERE lower(target_name) = lower(?) LIMIT 1", (target_name,)
    )
    return cur.fetchone() is not None


__all__ = [
    # core path helpers
    "get_acquisition_id_by_target",
    "list_financial_items",
    "get_item_amount",
    "compute_percentage",
    "prettify_percentage",
    # distraction helpers
    "get_fx_rate",
    "list_quarterly_eps",
    "acquisition_exists",
]