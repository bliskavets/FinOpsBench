import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper that executes a query expected to return a single integer value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_total_trading_days(company: str, year: int) -> int:
    """
    Return the total number of trading days that were analysed for the given
    company and year.

    Arguments:
        company: Name of the company (exact match in DB)
        year: Four-digit calendar year

    Returns:
        Integer representing the count of trading days.
    """
    query = (
        "SELECT total_trading_days FROM market_risk_gains "
        "WHERE company = ? AND year = ?"
    )
    value = _fetch_single_value(query, (company, year))
    if value is None:
        raise ValueError("Trading days information not found for given company/year.")
    return value


def get_gain_days_above_threshold(company: str, year: int, threshold_millions: int = 200) -> int:
    """
    Return the number of days in which gains exceeded the given dollar threshold
    (expressed in millions) for the specified company and year.

    Although the underlying table stores only the >$200m figure, the parameter
    is kept so that an agent must supply the correct threshold and cannot rely
    on a hidden constant.
    """
    if threshold_millions != 200:
        raise NotImplementedError(
            "Synthetic DB currently contains data only for the 200-million threshold."
        )

    query = (
        "SELECT gain_days_exceeding_200m FROM market_risk_gains "
        "WHERE company = ? AND year = ?"
    )
    value = _fetch_single_value(query, (company, year))
    if value is None:
        raise ValueError("Gain-days information not found for given company/year.")
    return value


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """
    Compute percentage = part / whole * 100 and return it as a string formatted
    with the requested number of decimal places and a trailing percentage sign.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with zero denominator.")
    percentage = (part / whole) * 100
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(percentage)
