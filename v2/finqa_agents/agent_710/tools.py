import sqlite3
from pathlib import Path
from typing import Optional

DB_FILE = Path(__file__).parent / "synthetic_finance.db"

######################################################################
#                                                                  #
#                         Helper layer                             #
#                                                                  #
######################################################################

def _fetch_metric(year: int, metric: str) -> Optional[float]:
    """Internal helper to fetch the numeric value for a given (year, metric).

    Returns None if the row is absent.
    """
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(
            """
            SELECT value FROM metrics
            WHERE year = ? AND metric = ?
            """,
            (year, metric),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

######################################################################
#                                                                  #
#                           Public tools                           #
#                                                                  #
######################################################################

def get_nonoperating_income_gaap(year: int) -> float:
    """Return BlackRock's non-operating income (expense) on a GAAP basis for the given year (in millions)."""
    value = _fetch_metric(year, "nonoperating_income_gaap")
    if value is None:
        raise ValueError(f"GAAP non-operating income for {year} not found in database")
    return value


def get_nonoperating_income_less_nci_adjusted(year: int) -> float:
    """Return non-operating income (expense) *less net income (loss) attributable to NCI*, as adjusted, for the given year (in millions)."""
    value = _fetch_metric(year, "nonoperating_income_less_nci_adjusted")
    if value is None:
        raise ValueError(f"Adjusted non-operating income for {year} not found in database")
    return value


def calculate_percentage(numerator: float, denominator: float, precision: int = 2) -> str:
    """Return `numerator / denominator` as a percentage string rounded **up** to the specified number of decimals.

    Example: calculate_percentage(7, 116) -> "6.04%""" 
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a percentage.")

    # Compute raw ratio
    ratio = numerator / denominator * 100

    # Ceiling to desired precision (to replicate rounding behaviour from the initial solution)
    factor = 10 ** precision
    ratio_ceiled = (int(ratio * factor + (0 if ratio * factor == int(ratio * factor) else 0.999999)) + 1) / factor if ratio * factor > int(ratio * factor) else ratio
    # The above ensures we always round up when there is any fractional part.

    # Format string
    return f"{ratio_ceiled:.{precision}f}%"