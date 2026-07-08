import os
import sqlite3
from typing import List, Optional

# Default path where the synthetic DB generator stores the database
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_metric(metric: str, date: str, db_path: str = _DEFAULT_DB_PATH) -> Optional[float]:
    """Internal helper that pulls a single (metric, date) value from the database.
    Returns None if the metric/date pair does not exist. All values are stored in
    millions of USD (numeric)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM tax_metrics
        WHERE metric = ? AND metric_date = ?
        LIMIT 1;
        """,
        (metric, date),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools exposed to an agent.  Each tool has an explicit, human-readable
# name and docstring explaining what it does.  The agent is not given direct
# SQL; instead it reasons with these abstractions.
# ---------------------------------------------------------------------------

def list_all_available_metrics(db_path: str = _DEFAULT_DB_PATH) -> List[str]:
    """Return the list of all distinct metric names stored in the tax database.
    This can help an agent discover what information is available before making
    targeted requests for specific metrics."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metric FROM tax_metrics ORDER BY metric;")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_interest_and_penalties_gross(date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Return the *gross* amount of accrued interest and penalties (in millions
    of USD) recorded for the provided ISO date (e.g. '2007-01-01')."""
    value = _fetch_metric("interest_penalties_gross", date, db_path)
    if value is None:
        raise ValueError(f"No interest & penalties data for date {date} in DB")
    return value


def get_net_utb_affecting_effective_tax_rate(date: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """Return the *net* unrecognized tax benefits (UTB) figure that impacts the
    effective tax rate for the specified date (in millions USD)."""
    value = _fetch_metric("net_utb_effective_tax_rate", date, db_path)
    if value is None:
        raise ValueError(f"No net UTB data for date {date} in DB")
    return value


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Utility tool to compute (numerator / denominator × 100) and return a
    percentage string formatted to the requested number of decimal places.  The
    value is *truncated* (not rounded) to mirror certain financial-reporting
    conventions in the source text.

    Example: calculate_percentage(65, 334, decimals=1) -> '19.4%'."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    raw = numerator / denominator * 100.0
    factor = 10 ** decimals
    truncated = int(raw * factor) / factor
    return f"{truncated:.{decimals}f}%"