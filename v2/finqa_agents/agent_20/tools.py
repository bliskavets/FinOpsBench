import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Tools file (base version) – abstractions over the synthetic finance DB
# ---------------------------------------------------------------------------
# Every function here is meant to be callable by an LLM agent via the smol-agents
# "Tool" interface.  Therefore, keep signatures simple (pure-python types) and
# add concise docstrings that can be shown to the model.
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed to the agent)
###############################################################################

def _fetch_one(query: str, params: tuple = ()):  # -> single scalar value
    """Run a SELECT that is expected to return a single row, single column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT that returns multiple rows (full list)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools
###############################################################################

def get_total_trading_days(year: int) -> int:
    """Return the number of trading days recorded in the database for the given year."""
    q = """SELECT COUNT(*) FROM market_daily_results WHERE year = ?"""
    return _fetch_one(q, (year,))


def get_days_with_gain_above(year: int, gain_threshold_mil: float) -> int:
    """Return how many trading days in *year* had a gain strictly greater than
    *gain_threshold_mil* (in USD millions)."""
    q = (
        "SELECT COUNT(*) FROM market_daily_results WHERE year = ? AND gain_loss_mil > ?"
    )
    return _fetch_one(q, (year, gain_threshold_mil))


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Utility helper to convert *part* / *whole* into a percentage rounded to the
    specified number of *decimals* (default 1)."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero while computing percentage")
    return round(part / whole * 100.0, decimals)


def list_daily_results(year: int) -> List[float]:
    """Return a list of all daily gain/loss values (in millions) for *year*.
    This is mostly for diagnostic / exploratory use by the agent."""
    q = "SELECT gain_loss_mil FROM market_daily_results WHERE year = ? ORDER BY trading_date"
    rows = _fetch_all(q, (year,))
    return [r[0] for r in rows]