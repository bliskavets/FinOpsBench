import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # All tools assume DB is generated at this path


def _fetch_rate(year: int, metric: str) -> Union[float, None]:
    """Internal helper to fetch a single numeric borrowing-rate value.

    Parameters
    ----------
    year : int
        Calendar year to query (e.g., 2015).
    metric : str
        Either ``"coupon"`` or ``"effective_after_swaps"``.

    Returns
    -------
    float | None
        The stored percentage value if found, otherwise ``None``.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM borrowing_rates WHERE year = ? AND metric = ?;",
            (year, metric),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()


# =============================== PUBLIC TOOLS ===============================

def get_coupon_rate_for_year(year: int) -> float:
    """Return Morgan Stanley's weighted-average coupon rate for long-term borrowings.

    Examples
    --------
    >>> get_coupon_rate_for_year(2015)
    4.0
    """
    result = _fetch_rate(year, "coupon")
    if result is None:
        raise ValueError(f"Coupon rate for year {year} not found in database.")
    return result


def get_effective_borrowing_rate_after_swaps(year: int) -> float:
    """Return the effective average borrowing rate for long-term borrowings *after* swaps.

    Examples
    --------
    >>> get_effective_borrowing_rate_after_swaps(2015)
    2.1
    """
    result = _fetch_rate(year, "effective_after_swaps")
    if result is None:
        raise ValueError(
            f"Effective borrowing rate (after swaps) for year {year} not found in database."
        )
    return result
