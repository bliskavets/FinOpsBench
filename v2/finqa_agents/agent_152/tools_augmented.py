import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import List

"""
-------------------------------------------------------------------------------
 tools_augmented.py – expanded toolset for the *augmented* database
-------------------------------------------------------------------------------
This module exposes a richer and slightly more granular set of helper functions
("tools") that an agent can invoke to reason over the augmented synthetic
finance database created by `synthetic_db_generator_augmented.py`.

The idea is to make the retrieval path toward the final answer (MRRP
assets-to-obligation ratio for 2012) span *multiple* hops instead of a single
function call.

Key design decisions:
1.  The agent first needs to discover the internal `plan_id` that corresponds
    to the public identifier "MRRP".
2.  Given that `plan_id`, the agent can query individual metrics (assets,
    obligation, contribution, …) for a concrete year.  A single query returns
    just one scalar, therefore two queries are required to compute the ratio.
3.  Several auxiliary / distracting tools are provided (e.g. listing all plan
    codes, enumerating available metrics) which enlarge the action space and
    make the environment less trivial.
-------------------------------------------------------------------------------
"""

DB_PATH = Path(__file__).with_name("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Low-level helper (internal)
# ---------------------------------------------------------------------------

def _query_one(sql: str, params: tuple):
    """Run the SQL and return the first column of the first row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


def _query_all(sql: str, params: tuple):
    """Run the SQL and return all rows (list of tuples)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_plan_id_by_code(plan_code: str) -> int:
    """
    Given the *short* public identifier of a retirement plan (e.g. "MRRP",
    "SSP"), return the internal numeric `plan_id` from the master table.  If
    the code is unknown, a `ValueError` is raised.

    Example
    -------
    >>> get_plan_id_by_code("MRRP")
    1  # (Your value may differ depending on how the DB was generated.)
    """
    pid = _query_one(
        "SELECT plan_id FROM retirement_plans WHERE plan_code = ?;", (plan_code,)
    )
    if pid is None:
        raise ValueError(f"Unknown plan_code: {plan_code}")
    return int(pid)


def list_all_plan_codes() -> List[str]:
    """Return a list of all plan codes currently stored in the database."""
    rows = _query_all("SELECT plan_code FROM retirement_plans ORDER BY plan_code;", tuple())
    return [r[0] for r in rows]


def list_available_metrics(plan_id: int, year: int) -> List[str]:
    """
    Return a list of all metric names that exist for the specified `plan_id`
    and calendar `year`.  This can help an agent to discover what data points
    are stored for a given (plan, year) pair.
    """
    rows = _query_all(
        """
        SELECT metric
          FROM financial_metrics
         WHERE plan_id = ? AND year = ?
         ORDER BY metric;
        """,
        (plan_id, year),
    )
    return [r[0] for r in rows]


def get_metric_amount(plan_id: int, year: int, metric: str) -> float:
    """
    Fetch the numeric `amount` (in *millions* of USD) for a specific metric of
    a retirement plan in a given year.  Metric names are *lower-case* strings,
    e.g. "assets", "obligation", "contribution".

    Example
    -------
    >>> pid = get_plan_id_by_code("MRRP")
    >>> get_metric_amount(pid, 2012, "assets")
    18.4
    """
    amt = _query_one(
        """
        SELECT amount
          FROM financial_metrics
         WHERE plan_id = ? AND year = ? AND metric = ?;
        """,
        (plan_id, year, metric.lower()),
    )
    if amt is None:
        raise ValueError(
            f"No metric '{metric}' available for plan_id={plan_id}, year={year}."
        )
    return float(amt)


# --------------------------- distractor tools ------------------------------

def get_average_assets(plan_id: int, start_year: int, end_year: int) -> float:
    """Return the **average** assets value across a year range (inclusive)."""
    rows = _query_all(
        """
        SELECT AVG(amount)
          FROM financial_metrics
         WHERE plan_id = ?
           AND year BETWEEN ? AND ?
           AND metric = 'assets';
        """,
        (plan_id, start_year, end_year),
    )
    return float(rows[0][0]) if rows and rows[0][0] is not None else 0.0


def get_total_contributions(plan_id: int, start_year: int, end_year: int) -> float:
    """Return the **sum** of contributions over a given period."""
    rows = _query_all(
        """
        SELECT SUM(amount)
          FROM financial_metrics
         WHERE plan_id = ?
           AND year BETWEEN ? AND ?
           AND metric = 'contribution';
        """,
        (plan_id, start_year, end_year),
    )
    return float(rows[0][0]) if rows and rows[0][0] is not None else 0.0