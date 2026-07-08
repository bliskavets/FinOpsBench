import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default path that all tools will use


def _fetch_metric(metric: str, year: int) -> Optional[float]:
    """Internal helper to retrieve a metric for a given year from the database.
    Returns None if the metric/year combination is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_millions
            FROM financials
            WHERE metric = ? AND year = ?
            LIMIT 1;
            """,
            (metric.lower(), year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools that an external agent can call
# ---------------------------------------------------------------------------

def get_cash_from_operations(year: int) -> float:
    """Return the amount of cash from operations (in millions) for the given year."""
    result = _fetch_metric("cash from operations", year)
    if result is None:
        raise ValueError(f"Cash from operations for year {year} not found in database.")
    return result


def get_non_cash_items(year: int) -> float:
    """Return the amount of non-cash items (in millions) for the given year."""
    result = _fetch_metric("non cash items", year)
    if result is None:
        raise ValueError(f"Non-cash items for year {year} not found in database.")
    return result


def calculate_percentage(numerator: float, denominator: float, rounded: int = 0) -> str:
    """Return *numerator / denominator* expressed as a percentage string.

    Parameters
    ----------
    numerator : float
        The top part of the fraction.
    denominator : float
        The bottom part of the fraction. Must be non-zero.
    rounded : int, default 0
        How many decimal places to round the percentage to. Defaults to 0 for an
        integer percentage.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100
    pct_rounded = round(pct, rounded)
    # If no decimal places requested, ensure we output as an integer percentage
    if rounded == 0:
        pct_rounded = int(pct_rounded)
    return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not required for the target question but 
# provided to make the environment richer)
# ---------------------------------------------------------------------------

def get_capital_expenditures(year: int) -> float:
    """Return capital expenditures (in millions) for the given year.
    This metric is *not* necessary to answer the target question, but is
    intentionally exposed to enlarge the tool set and potentially distract
    simpler agents.
    """
    result = _fetch_metric("capital expenditures", year)
    if result is None:
        raise ValueError(f"Capital expenditures for year {year} not found in database.")
    return result