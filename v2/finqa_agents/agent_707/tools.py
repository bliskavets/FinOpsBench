import sqlite3
from pathlib import Path
from typing import Dict, List

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Low-level helpers (internal – NOT exposed as tools)                     #
###########################################################################

def _query_single_value(sql: str, params: tuple):
    """Run a SQL query that is expected to return exactly **one** row with
    **one** column and return that scalar value. An exception is raised if no
    row is found. This tiny helper is kept internal so that the agent can only
    access the database through the sanctioned abstractions defined below.
    """

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("No data found for parameters: %s" % (params,))

    # SQLite always returns tuples – we expect a single column → index 0
    return row[0]

###########################################################################
# ---------------------------  Public Tools  ---------------------------- #
###########################################################################


def get_operating_lease_metric_amount(year: int, metric: str) -> float:
    """Return the amount, in *millions of USD*, of the requested operating-lease
    metric for the given fiscal **year**.

    Example usage (pseudocode):
        amount_2006 = get_operating_lease_metric_amount(2006, "minimum rental")
    """
    sql = (
        """
        SELECT amount_millions
        FROM   OperatingLeaseExpense
        WHERE  year   = ?
          AND  lower(metric) = lower(?)
        """
    )
    return float(_query_single_value(sql, (year, metric)))


def list_available_operating_lease_metrics() -> List[str]:
    """Return a sorted list of distinct metric names available in the
    OperatingLeaseExpense table. This can help the agent discover the correct
    *metric* string to pass to other tools."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metric FROM OperatingLeaseExpense;")
    metrics = sorted([row[0] for row in cur.fetchall()])
    conn.close()
    return metrics


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    The formula is: ((new – old) / old) * 100.
    The result is rounded to **one decimal place**, matching the expected
    formatting of the final answer in this task (e.g., 42.4).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change")
    return round(((new_value - old_value) / old_value) * 100, 1)

###########################################################################
# What tools should be visible to the agent orchestrator?                 #
###########################################################################

__all__ = [
    "get_operating_lease_metric_amount",
    "list_available_operating_lease_metrics",
    "calculate_percentage_change",
]