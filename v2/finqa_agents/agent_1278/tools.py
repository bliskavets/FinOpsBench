import os
import sqlite3
from typing import Union

# -----------------------------------------------------------------------------
# Utility layer – internal helper to open a read-only connection to the SQLite
# file produced by ``synthetic_db_generator.py``.  The path can be overridden
# by setting the environment variable ``SYNTHETIC_FINANCE_DB`` (useful in tests).
# -----------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_scalar(sql: str, params: tuple) -> Union[int, float]:
    """Run a scalar SQL query and return the single value produced."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No result returned from database for query: %s" % sql)
    return row[0]

# -----------------------------------------------------------------------------
# Public tool functions – these are the ONLY entry points the agent will see.
# Each function is deliberately small and single-purpose so that an agent must
# compose several calls (multi-hop reasoning) to obtain the final answer.
# -----------------------------------------------------------------------------

def fetch_investment_income_loss_net(year: int) -> float:
    """
    Retrieve the line-item amount (in millions of dollars) reported as
    "investment income (loss) net" for a given calendar *year*.
    Example: ``fetch_investment_income_loss_net(2008) -> 89``.
    """
    sql = "SELECT amount_millions FROM investment_income_loss_net WHERE year = ?;"
    return _query_scalar(sql, (year,))


def subtract(minuend: float, subtrahend: float) -> float:
    """
    Compute *minuend – subtrahend* and return the arithmetic difference.
    Designed to be chained with numeric outputs from other tools.
    """
    return minuend - subtrahend


def percentage_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change from *old_value* to *new_value* using the
    formula ``((new_value – old_value) / abs(old_value)) * 100``.
    Returns a signed floating-point percentage.
    Although the final answer expected for this task is the *absolute* change
    (difference), this helper is provided to mirror the wording of the
    question and to add an additional reasoning path for the agent.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero for percentage change calculation")
    return ((new_value - old_value) / abs(old_value)) * 100.0