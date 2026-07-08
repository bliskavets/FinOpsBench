import sqlite3
from typing import List, Tuple, Dict, Any

"""
Augmented toolset for interacting with the richer synthetic_finance.db created by
synthetic_db_generator_augmented.py.  The tools are intentionally split so that
an agent has to chain multiple calls to arrive at the final answer.  A handful
of distraction helpers are also provided which *do not* contribute to solving
our target task but look equally plausible.
"""

_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run *read-only* SQL against the finance DB and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Core, *useful* tools for the task
# ---------------------------------------------------------------------------

def list_reporting_months(year: int) -> List[str]:
    """Return all month names (lower-case) that appear in the reporting_periods
    table for *year*.
    Example: list_reporting_months(2012) → ["january", "february", …].
    """
    rows = _query(
        """
        SELECT month_name FROM reporting_periods
        WHERE year = ? ORDER BY month;
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_period_id(month_name: str, year: int = 2012) -> int:
    """Given a month name (e.g. "october") and optional year, return the primary
    key *id* from reporting_periods.  Raises ValueError if not found."""
    rows = _query(
        "SELECT id FROM reporting_periods WHERE lower(month_name) = lower(?) AND year = ?;",
        (month_name, year),
    )
    if not rows:
        raise ValueError(f"No period id for {month_name} {year}.")
    return rows[0][0]


def get_repurchase_summary(period_id: int) -> Dict[str, Any]:
    """Return the repurchase_summary row for *period_id* as a dict with keys
    [total_shares_purchased, avg_price_paid, shares_public_program,
    max_shares_remaining].  Raises ValueError if none exists."""
    cols = [
        "total_shares_purchased",
        "avg_price_paid",
        "shares_public_program",
        "max_shares_remaining",
    ]
    rows = _query(
        f"SELECT {', '.join(cols)} FROM repurchase_summary WHERE period_id = ?;",
        (period_id,),
    )
    if not rows:
        raise ValueError(f"No repurchase summary for period_id={period_id}")
    return dict(zip(cols, rows[0]))


def compute_range(values: List[float]) -> float:
    """Compute mathematical range (max – min) rounded to 2 decimal places."""
    if not values:
        raise ValueError("No values to compute range.")
    return round(max(values) - min(values), 2)


# ---------------------------------------------------------------------------
# Distraction / supplementary tools (do *not* help with final answer)
# ---------------------------------------------------------------------------

def get_daily_close_prices(period_id: int) -> List[float]:
    """Return a list of *close* prices from daily_price_history for the supplied
    period_id.  Purely for distraction in this task."""
    rows = _query(
        "SELECT close FROM daily_price_history WHERE period_id = ? ORDER BY trade_date;",
        (period_id,),
    )
    return [r[0] for r in rows]


def executive_compensation_for(name_substr: str) -> List[Tuple[str, int, float, float]]:
    """Return executive compensation rows whose exec_name contains *name_substr*.
    This is unrelated to the stock-price question but looks enticing."""
    like_expr = f"%{name_substr}%"
    return _query(
        "SELECT exec_name, year, cash_bonus, stock_award FROM executive_compensation WHERE exec_name LIKE ?;",
        (like_expr,),
    )


# ---------------------------------------------------------------------------
# Convenience tool – blend of useful & generic
# ---------------------------------------------------------------------------

def get_average_prices_for_months(month_names: List[str], year: int = 2012) -> List[float]:
    """Helper that chains get_period_id() + get_repurchase_summary() for each
    provided month name and returns a list of avg_price_paid values.  This is a
    thin wrapper designed to **reduce** the number of hops required for an
    advanced agent, but the same result can be achieved via individual calls.
    """
    prices: List[float] = []
    for m in month_names:
        pid = get_period_id(m, year)
        summary = get_repurchase_summary(pid)
        prices.append(summary["avg_price_paid"])
    return prices
