import os
import sqlite3
from typing import Optional

# -----------------------------------------------------------------------------
# tools.py – Abstractions that an agent can invoke
# -----------------------------------------------------------------------------
# The agent is NOT allowed to issue raw SQL.  Instead, a handful of narrowly
# scoped helper functions are provided that wrap all DB interaction.  Solving
# the task therefore requires combining several tools in sequence (multi-hop).
# -----------------------------------------------------------------------------

# Location of the SQLite DB can be overridden via environment variable so that
# the same tools file works for both the base and the augmented environments.
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_metric(year: int, metric: str) -> float:
    """Low-level helper (NOT exposed to the agent) that fetches a metric."""
    conn: Optional[sqlite3.Connection] = None
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM financial_metrics WHERE year = ? AND metric = ?;",
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric}' for year {year} not found in DB.")
        return float(row[0])
    finally:
        if conn is not None:
            conn.close()


# -----------------------------------------------------------------------------
# Public tools (visible to the agent)
# -----------------------------------------------------------------------------

def get_net_revenue(year: int) -> float:
    """Return the company’s net revenue for the given fiscal year (numeric)."""
    return _query_metric(year, "net_revenue")


def get_net_income(year: int) -> float:
    """Return the company’s net income for the given fiscal year (numeric)."""
    return _query_metric(year, "net_income")


def calculate_percentage(numerator: float, denominator: float) -> float:
    """Compute (numerator / denominator) * 100 as a floating-point percentage."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage.")
    return (numerator / denominator) * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a string with the given decimals and a '%' sign.

    Example: format_as_percentage(5.543, 1) -> '5.5%'
    """
    return f"{round(value, decimals)}%"