import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Create (and cache) a read-only SQLite connection to the finance DB."""
    # uri mode opens in read-only to prevent accidental writes by an agent
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _query_single_value(segment: str, metric: str, year: int) -> Optional[int]:
    """Internal helper that returns a single integer value from the DB."""
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT value_millions
          FROM segment_financials
         WHERE segment = ?
           AND metric  = ?
           AND year    = ?
        """,
        (segment, metric, year),
    )
    row = cur.fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools for the agent
# ---------------------------------------------------------------------------

def get_pre_tax_earnings_institutional_client_services(year: int) -> int:
    """Return the pre-tax earnings (in millions USD) for the Institutional Client Services segment for a given year."""
    value = _query_single_value(
        segment="Institutional Client Services",
        metric="Pre-Tax Earnings",
        year=year,
    )
    if value is None:
        raise ValueError("No data found for the requested year.")
    return value


def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """Calculate the percentage change from previous_value to current_value.

    The result is returned as a positive/negative floating-point percentage (e.g. 10.5 for +10.5%)."""
    if previous_value == 0:
        raise ZeroDivisionError("Previous value cannot be zero when computing percentage change.")
    return (current_value - previous_value) / previous_value * 100
