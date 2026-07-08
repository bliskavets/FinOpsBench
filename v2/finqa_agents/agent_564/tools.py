import sqlite3
from pathlib import Path
from typing import Union

"""tools.py – Abstracted helpers for the agent

These tools expose just the right layer of indirection so that an agent
must combine two independent calls (data-retrieval + arithmetic) to reach
an answer.  Direct SQL access is *not* provided.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).with_suffix("") / "synthetic_finance.db"


def _query_single_value(sql: str, params: tuple = ()) -> Union[float, int]:
    """Return the first column of the first row from *sql* (helper)."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results for params %s" % (params,))
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions (these will be visible to the agent)
# ---------------------------------------------------------------------------

def get_interest_penalties_accrual(year: int) -> float:
    """
    Retrieve the accrued balance for interest & penalties for a given *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2015, 2016).

    Returns
    -------
    float
        Balance amount reported for that fiscal year (in the same units as
        the disclosure – millions of USD in this synthetic data set).
    """
    sql = """
        SELECT amount
        FROM balances
        WHERE year = ?
          AND category = 'interest_and_penalties_accrued'
    """
    return float(_query_single_value(sql, (year,)))


def percentage_increase(new_value: float, old_value: float) -> float:
    """
    Compute the percentage increase from *old_value* ➜ *new_value*.

    The value is rounded to 2 decimal places to mirror typical financial
    reporting precision.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot calculate percentage increase.")
    return round((new_value - old_value) / old_value * 100, 2)
