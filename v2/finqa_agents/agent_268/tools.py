import os
import sqlite3
from typing import Union

# Default path to the synthetic database.  The environment variable allows
# overriding the location when needed (e.g., during evaluation).
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _query_metric(segment: str, year: int, metric: str) -> float:
    """Internal helper that fetches a single metric value (in millions).

    Args:
        segment: Business segment name, e.g. "Investment Management".
        year:    Fiscal year, e.g. 2012.
        metric:  Metric key stored in the DB, e.g. "transaction_revenues".

    Returns:
        The metric value as a float (millions of USD).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM investment_management_financials
        WHERE segment = ? AND year = ? AND metric = ?;
        """,
        (segment, year, metric),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"Metric '{metric}' for segment '{segment}' and year {year} not found in DB."
        )

    return float(row[0])


# ========== Publicly exposed tools (imported by agents) ==========

def get_transaction_revenues(segment: str, year: int) -> float:
    """Return the transaction revenues (in millions of USD) for the given segment and year."""
    return _query_metric(segment, year, "transaction_revenues")


def get_total_net_revenues(segment: str, year: int) -> float:
    """Return the total net revenues (in millions of USD) for the given segment and year."""
    return _query_metric(segment, year, "total_net_revenues")


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Compute the percentage of `numerator` over `denominator`.

    The resulting value is rounded to the nearest whole number and returned as
    a human-readable string with a trailing percent sign, e.g., "8%".
    """
    if denominator == 0:
        raise ValueError("Denominator is zero; cannot compute percentage.")

    percent_value = round((numerator / denominator) * 100)
    return f"{percent_value}%"