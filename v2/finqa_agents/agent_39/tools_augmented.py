import sqlite3
from typing import List, Union

"""
Augmented Tool Layer
--------------------
These tools expose higher-level, human-readable operations on top of the
augmented synthetic_finance.db produced by synthetic_db_generator_augmented.py.
No direct SQL should be needed by the agent – it must rely on these helper
functions.

IMPORTANT:  The goodwill *closing* balance for any fiscal year is no longer
stored in a single column.  Instead, it must be reconstructed by adding the
opening balance for that year with all in-year adjustment rows.  Accordingly,
the tools are designed so that an agent can:

1. Resolve a metric name (e.g. "goodwill") into an internal id.
2. Fetch the opening balance for a given metric/year.
3. Fetch OR aggregate the individual adjustment amounts for that same
   metric/year.
4. Combine opening balance and total adjustments to derive the closing
   balance.
5. Compare closing balances between years by computing the percentage change.

Several extra / distracting tools are exported to enlarge the search space so
that the correct path requires careful reasoning.
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params=()):
    """Execute a query expected to return exactly one row; return first col."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Query returned no result for params {params}")
    return row[0]


def _fetch_all(query: str, params=()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# CORE TOOLS – required to reach the answer
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Return the primary-key id for a given metric name (case insensitive)."""
    return int(_fetch_one("SELECT metric_id FROM metrics WHERE LOWER(name)=LOWER(?)", (metric_name,)))


def get_opening_balance(metric_name: str, fiscal_year: int) -> int:
    """Fetch the opening balance for the requested metric and fiscal year."""
    metric_id = get_metric_id(metric_name)
    query = """
        SELECT opening_balance
        FROM   metric_opening_balance
        WHERE  metric_id = ? AND fiscal_year = ?
    """
    return int(_fetch_one(query, (metric_id, fiscal_year)))


def list_adjustments(metric_name: str, fiscal_year: int) -> List[int]:
    """Return *all* adjustment amounts (could be +/-) for a metric & year."""
    metric_id = get_metric_id(metric_name)
    rows = _fetch_all(
        """
        SELECT amount FROM metric_adjustments
        WHERE metric_id = ? AND fiscal_year = ?
        """,
        (metric_id, fiscal_year),
    )
    # convert rows [(x,), (y,), ...] into [x, y, ...]
    return [int(r[0]) for r in rows]


def total_adjustments(metric_name: str, fiscal_year: int) -> int:
    """Aggregate the adjustment amounts for convenience (one hop-shortcut)."""
    return sum(list_adjustments(metric_name, fiscal_year))


def compute_closing_balance(metric_name: str, fiscal_year: int) -> int:
    """Derive closing balance = opening + total adjustments."""
    return get_opening_balance(metric_name, fiscal_year) + total_adjustments(metric_name, fiscal_year)


def calc_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Generic utility to compute percentage change from old_value → new_value."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero for percentage change calculation")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# DISTRACTOR TOOLS – *not* required, but visible to the agent
# ---------------------------------------------------------------------------

def random_metric_year_close(fiscal_year: int) -> int:
    """Return the closing balance of a randomly chosen *non-goodwill* metric.
    Serves as a decoy so agents that pick arbitrary tools may be misled."""
    import random

    metric_row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE name <> 'goodwill' ORDER BY RANDOM() LIMIT 1"
    )
    metric_id = metric_row  # already int
    # compute closing by definition
    open_bal = int(
        _fetch_one(
            "SELECT opening_balance FROM metric_opening_balance WHERE metric_id=? AND fiscal_year=?",
            (metric_id, fiscal_year),
        )
    )
    adj_sum = int(
        _fetch_one(
            "SELECT COALESCE(SUM(amount), 0) FROM metric_adjustments WHERE metric_id=? AND fiscal_year=?",
            (metric_id, fiscal_year),
        )
    )
    return open_bal + adj_sum


__all__ = [
    "get_metric_id",
    "get_opening_balance",
    "list_adjustments",
    "total_adjustments",
    "compute_closing_balance",
    "calc_percentage_change",
    "random_metric_year_close",
]
