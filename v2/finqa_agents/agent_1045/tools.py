import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"

############################
# Database helper (private)
############################

def _fetch_one(query: str, params: Tuple = ()):
    """Utility wrapper to execute a query and fetch a single row from the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

##########################################
# Public tools available to the LLM agent
##########################################

def get_expected_dividends_next_twelve_months() -> float:
    """Return the company-reported expected total cash dividends (in millions USD) to be paid over the next twelve months.
    Data source: dividend_forecasts table (forecast_period_description == "next twelve months")."""
    row = _fetch_one(
        """
        SELECT expected_total_dividends_mm
          FROM dividend_forecasts
         WHERE LOWER(forecast_period_description) = 'next twelve months'
         LIMIT 1;
        """
    )
    if row is None:
        raise ValueError("No forecast for the next twelve months found in DB")
    return float(row[0])

def get_latest_dividend_announcement() -> Tuple[str, float, str]:
    """Return details (announcement_date, dividend_per_share, frequency) of the most recent dividend announcement.
    Recency is determined by the maximum announcement_date present in the dividend_announcements table."""
    row = _fetch_one(
        """
        SELECT announcement_date, dividend_per_share, frequency
          FROM dividend_announcements
         ORDER BY announcement_date DESC
         LIMIT 1;
        """
    )
    if row is None:
        raise ValueError("Dividend announcement data not found in DB")
    announcement_date, per_share, frequency = row
    return announcement_date, float(per_share), frequency

def calculate_annual_dividend_per_share(dividend_per_share: float, frequency: str) -> float:
    """Convert a periodic dividend per-share amount into an annualised figure.

    Parameters
    ----------
    dividend_per_share : float
        The dividend amount paid per share each period (USD).
    frequency : str
        Payment frequency (e.g., 'quarterly', 'semi-annual', 'annual').

    Returns
    -------
    float
        Annualised dividend per share (USD).
    """
    freq = frequency.lower().strip()
    if freq == "quarterly":
        multiplier = 4
    elif freq == "semi-annual" or freq == "semiannual":
        multiplier = 2
    elif freq == "annual":
        multiplier = 1
    else:
        raise ValueError(f"Unsupported dividend frequency: {frequency}")
    return dividend_per_share * multiplier

__all__ = [
    "get_expected_dividends_next_twelve_months",
    "get_latest_dividend_announcement",
    "calculate_annual_dividend_per_share",
]