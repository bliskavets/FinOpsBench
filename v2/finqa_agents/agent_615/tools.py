import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # Default path used by the DB generator

# ---------------------------------------------------------------------------
# Low-level internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(metric_name: str) -> Optional[float]:
    """Internal helper that returns a single numeric percentage for a metric.

    Parameters
    ----------
    metric_name : str
        The canonical metric name as stored in the DB (e.g. ``"dividend_yield"``).

    Returns
    -------
    Optional[float]
        The numeric percentage value if the metric exists, otherwise ``None``.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT value_percentage FROM assumptions WHERE name = ?;", (metric_name,)
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------

def list_available_assumptions() -> List[str]:
    """Return the list of all metric / assumption names stored in the database.

    An agent may use this tool to discover what quantitative assumptions are
    available before deciding which dedicated getter to call.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM assumptions ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_assumption_value(metric_name: str) -> Optional[float]:
    """Generic accessor that returns the numeric value (as percentage) for a metric.

    While convenient, this function still requires the agent to know the exact
    canonical name used in the database.  Dedicated helpers are provided for
    the most common metrics.
    """
    return _fetch_single_value(metric_name)

# ---------------------------------------------------------------------------
# Dedicated helpers for frequently used metrics
# ---------------------------------------------------------------------------

def get_weighted_average_risk_free_rate() -> Optional[float]:
    """Return the weighted-average risk-free rate as a percentage (e.g., 1.58)."""
    return _fetch_single_value("weighted_average_risk_free_rate")


def get_dividend_yield() -> Optional[float]:
    """Return the dividend yield as a percentage (e.g., 1.00)."""
    return _fetch_single_value("dividend_yield")

# ---------------------------------------------------------------------------
# Additional (distractor) helpers – may be useful in other tasks
# ---------------------------------------------------------------------------

def get_weighted_average_volatility() -> Optional[float]:
    """Return the weighted-average volatility assumption (percentage value)."""
    return _fetch_single_value("weighted_average_volatility")


def get_weighted_average_grant_date_fair_value() -> Optional[float]:
    """Return the weighted-average grant-date fair value (percentage or absolute)."""
    return _fetch_single_value("weighted_average_grant_date_fair_value")
