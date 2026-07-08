import sqlite3
from typing import List, Tuple, Optional

# IMPORTANT: All tools operate on the *augmented* database that is built by
# synthetic_db_generator_augmented.py.  The schema created there is:
#   1. quarterly_market_risk_summary (year, quarter, gain_days, loss_days)
#   2. market_risk_daily (trade_date, year, pnl_type, amount)
#
# Every helper below is an *abstraction* on top of those tables – an agent is
# **not** allowed to run raw SQL.

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _query_single_value(query: str, params: Tuple) -> Optional[int]:
    """Run a SQL query that is expected to return a single integer cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _query_all_rows(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run a SQL query and return **all** rows (each row is a tuple)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                      TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------


def list_quarters_for_year(year: int) -> List[int]:
    """
    Return the list of fiscal quarters available for *year* in the market-risk
    dataset.  Quarters are integers 1–4.  The list is sorted in ascending order.
    """
    rows = _query_all_rows(
        """
        SELECT quarter FROM quarterly_market_risk_summary
        WHERE year = ?
        ORDER BY quarter;
        """,
        (year,),
    )
    return [row[0] for row in rows]


def get_quarterly_gain_and_loss_days(year: int, quarter: int) -> Tuple[int, int]:
    """
    For the given *year* and *quarter*, return a tuple *(gain_days, loss_days)*
    describing how many trading days recorded gains vs. losses.
    If the combination does not exist, an exception is raised.
    """
    row = _query_all_rows(
        """
        SELECT gain_days, loss_days
        FROM quarterly_market_risk_summary
        WHERE year = ? AND quarter = ?;
        """,
        (year, quarter),
    )
    if not row:
        raise ValueError(f"No quarterly data for year={year}, quarter={quarter}.")
    return row[0][0], row[0][1]


def get_total_gain_trading_days_for_year(year: int) -> int:
    """
    Aggregate the *quarterly* table to compute the total number of gain days in
    the specified *year*.
    """
    total = _query_single_value(
        """
        SELECT SUM(gain_days)
        FROM quarterly_market_risk_summary
        WHERE year = ?;
        """,
        (year,),
    )
    if total is None:
        raise ValueError(f"No data for year {year} in quarterly_market_risk_summary.")
    return total


def get_total_loss_trading_days_for_year(year: int) -> int:
    """
    Aggregate the *quarterly* table to compute the total number of loss days in
    the specified *year*.
    """
    total = _query_single_value(
        """
        SELECT SUM(loss_days)
        FROM quarterly_market_risk_summary
        WHERE year = ?;
        """,
        (year,),
    )
    if total is None:
        raise ValueError(f"No data for year {year} in quarterly_market_risk_summary.")
    return total


# ------------------------------ DISTRACTOR TOOLS ---------------------------
# These tools are *not* necessary to answer the target question but might look
# tempting to an unwary agent.  They add surface area and potential traps.
# ---------------------------------------------------------------------------


def get_daily_pnl_row_count(year: int, pnl_type: str) -> int:
    """
    Return the number of daily rows in *market_risk_daily* for the specified
    *year* and *pnl_type* (either 'gain' or 'loss').  The numeric result is the
    same as the quarterly aggregates **but the agent still has to perform the
    subtraction**.  Moreover, using the daily table is computationally heavier.
    """
    if pnl_type not in {"gain", "loss"}:
        raise ValueError("pnl_type must be 'gain' or 'loss'.")

    total = _query_single_value(
        """
        SELECT COUNT(*)
        FROM market_risk_daily
        WHERE year = ? AND pnl_type = ?;
        """,
        (year, pnl_type),
    )
    if total is None:
        raise ValueError(f"No daily rows for year {year} and pnl_type '{pnl_type}'.")
    return total


def get_sum_pnl_amount_for_quarter(year: int, quarter: int) -> float:
    """
    Return the *net* P&L amount (sum of 'amount' column) for the specified
    quarter.  This metric is *irrelevant* to counting days but serves as a red
    herring in the toolset.
    """
    # Determine first/last month of the quarter (1-3, 4-6, 7-9, 10-12)
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("quarter must be 1, 2, 3, or 4.")
    month_lo = (quarter - 1) * 3 + 1
    month_hi = month_lo + 2

    total = _query_single_value(
        """
        SELECT SUM(amount)
        FROM market_risk_daily
        WHERE year = ?
          AND CAST(substr(trade_date, 6, 2) AS INTEGER) BETWEEN ? AND ?;
        """,
        (year, month_lo, month_hi),
    )
    # When there are no trades in a quarter, SUM returns None; coerce to 0.0.
    return float(total or 0.0)
