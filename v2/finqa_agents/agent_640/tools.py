import sqlite3
from pathlib import Path
from typing import Tuple

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection to the synthetic DB."""
    # Using the immutable=1 query parameter makes the connection read-only.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)


def fetch_total_benefit_payments(region: str, period_label: str) -> float:
    """
    Return the total benefit payments for a given region and period.

    Parameters
    ----------
    region : str
        Region name as stored in the DB (e.g. "u.s.").
    period_label : str
        The period label exactly as it appears in the table (e.g. "2024-2028").

    Returns
    -------
    float
        The total amount of benefit payments for the specified selection.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT total_amount
            FROM benefit_payments
            WHERE region = ? AND period_label = ?
            """,
            (region.lower(), period_label),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for region='{region}', period='{period_label}'.")
        return float(row[0])


def fetch_period_year_bounds(region: str, period_label: str) -> Tuple[int, int]:
    """
    Return the inclusive start and end year for a region/period pair.

    Although the start and end year are identical for single-year periods, this
    helper is useful for multi-year spans such as ``2024-2028``.

    Returns
    -------
    Tuple[int, int]
        (start_year, end_year)
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT start_year, end_year
            FROM benefit_payments
            WHERE region = ? AND period_label = ?
            """,
            (region.lower(), period_label),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for region='{region}', period='{period_label}'.")
        return int(row[0]), int(row[1])
