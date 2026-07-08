"""tools_augmented.py – Higher-level, read-only wrappers on top of the
augmented synthetic_finance.db produced in step-5.

Only the objects listed in ``__all__`` will be visible to a tool-calling
agent.  Everything else is considered internal implementation detail.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Location of the *augmented* SQLite database that contains the star-schema
# lease-metric data as well as a handful of completely unrelated tables that
# should act as red herrings for indiscriminate agents.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###########################################################################
#                        ░ INTERNAL HELPERS ░                             #
###########################################################################


def _connect():
    """Return a *new* connection to the SQLite DB in read-only mode."""
    # The URI query param "mode=ro" forces read-only connections which is safer
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _scalar(sql: str, params: Tuple = ()):
    """Execute a query that is expected to return exactly one row × one col."""
    with _connect() as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data returned for params %s" % (params,))
    return row[0]


def _all(sql: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
    return rows

###########################################################################
#                         ░  PUBLIC  TOOLS  ░                             #
###########################################################################


def list_lease_metric_names() -> List[str]:
    """Return **all** distinct metric names available in the LeaseMetric table,
    sorted alphabetically.
    """
    rows = _all("SELECT metric_name FROM LeaseMetric ORDER BY metric_name ASC;")
    return [r[0] for r in rows]


def get_raw_metric_amount(year: int, metric_name: str) -> float:
    """Return the *un-adjusted* amount (in millions USD) for the given
    ``metric_name`` and fiscal ``year``.

    This value comes straight from the *LeaseMetricFact* table and therefore
    does **not** include any potential row-level adjustments present in the
    *LeaseMetricFactAdjustment* table.
    """
    sql = (
        """
        SELECT f.amount_mn
        FROM   LeaseMetricFact  AS f
               JOIN FiscalYear  AS y ON y.id = f.year_id
               JOIN LeaseMetric AS m ON m.id = f.metric_id
        WHERE  y.fiscal_year  = ?
          AND  lower(m.metric_name) = lower(?)
        """
    )
    return float(_scalar(sql, (year, metric_name)))


def sum_metric_adjustments(year: int, metric_name: str) -> float:
    """Return the *net* effect of all adjustments (could be positive, negative
    or zero) applicable to a particular metric/year combination.  If there are
    no adjustments, ``0.0`` is returned.
    """
    sql = (
        """
        SELECT COALESCE(SUM(a.adjustment_val), 0.0) AS net_adj
        FROM   LeaseMetricFactAdjustment AS a
               JOIN LeaseMetricFact       AS f ON f.id = a.fact_id
               JOIN FiscalYear            AS y ON y.id = f.year_id
               JOIN LeaseMetric           AS m ON m.id = f.metric_id
        WHERE  y.fiscal_year  = ?
          AND  lower(m.metric_name) = lower(?)
        """
    )
    return float(_scalar(sql, (year, metric_name)))


def get_final_metric_amount(year: int, metric_name: str) -> float:
    """Return the *fully-adjusted* amount for the requested metric & year.

    Formula:  raw_amount  +  sum_of_adjustments
    """
    raw = get_raw_metric_amount(year, metric_name)
    adj = sum_metric_adjustments(year, metric_name)
    return raw + adj


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute \% change from *old_value* → *new_value*, rounded to 1 decimal."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero")
    return round(((new_value - old_value) / old_value) * 100, 1)

# ------------------------------------------------------------------------
#                    ░  SUPPLEMENTARY / DISTRACTOR ░                      #
# The following helpers are *not* necessary for the official solution but
# are exposed on purpose to potentially mislead overly eager agents that do
# not read the question carefully.
# ------------------------------------------------------------------------


def total_outstanding_financial_guarantees() -> float:
    """Return the aggregate USD amount of all financial guarantees we have
    issued – totally irrelevant for the *minimum rental* question :)"""
    sql = "SELECT SUM(guarantee_usd) FROM FinancialGuarantee;"
    return float(_scalar(sql))


def list_open_legal_cases() -> List[Dict[str, str]]:
    """Return a list of all legal cases that are currently marked as 'open'."""
    rows = _all(
        "SELECT state, case_type FROM LegalCase WHERE lower(status) = 'open';"
    )
    return [dict(state=s, case_type=c) for (s, c) in rows]

###########################################################################
#  Symbols that should be available to the agent (everything else remains
#  hidden due to Python's normal module import rules + explicit * import*).
###########################################################################

__all__ = [
    # Core, task-relevant tools
    "list_lease_metric_names",
    "get_raw_metric_amount",
    "sum_metric_adjustments",
    "get_final_metric_amount",
    "calculate_percentage_change",
    # Optional distraction helpers
    "total_outstanding_financial_guarantees",
    "list_open_legal_cases",
]