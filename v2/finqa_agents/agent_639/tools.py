import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator


def _fetch_amount(entity: str, period: str, db_path: str = DB_PATH) -> Optional[float]:
    """Internal helper to fetch a single amount from the database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM obligations
        WHERE entity = ? AND period = ?
        """,
        (entity.lower(), period)
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ========================= PUBLIC TOOLS ========================= #

def get_obligation_amount_for_period(entity: str, period: str) -> float:
    """
    Retrieve the obligation amount (in millions of dollars) for a given entity and period.

    Arguments:
        entity: Name of the reporting entity (e.g., "bank", "non-bank", "parent company", "total").
        period: Reporting period (e.g., "2011", "2012", "thereafter").

    Returns:
        The obligation amount as a float. If the combination is not found, raises a ValueError.
    """
    amount = _fetch_amount(entity, period)
    if amount is None:
        raise ValueError(f"No obligation data found for entity '{entity}' in period '{period}'.")
    return amount


def compute_percentage(part: float, whole: float, precision: int = 2) -> float:
    """
    Compute the percentage that `part` represents of `whole`.

    Arguments:
        part: The numerator value.
        whole: The denominator value.
        precision: Number of decimal places in the returned percentage (default = 2).

    Returns:
        The calculated percentage rounded to the specified precision.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute a percentage of zero.")
    percentage = (part / whole) * 100
    return round(percentage, precision)
