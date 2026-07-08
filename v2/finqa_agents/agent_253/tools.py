import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Tool 1
# -----------------------------------------------------------------------------

def list_projected_payments(region: str) -> List[Dict[str, Any]]:
    """Return every projected‐benefit payment entry for the supplied region.

    Parameters
    ----------
    region : str
        Either "US" or "International" (case-insensitive).

    Returns
    -------
    list of dict
        Each dict has keys:  start_year, end_year, amount, currency.

    Example
    -------
    >>> list_projected_payments("International")
    [{'start_year': 2020, 'end_year': 2020, 'amount': 47.9,  'currency': 'USD'},
     ...
     {'start_year': 2025, 'end_year': 2029, 'amount': 308.3, 'currency': 'USD'}]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT start_year, end_year, amount, currency
          FROM projected_payments
         WHERE lower(region) = lower(?)
         ORDER BY start_year
        """,
        (region,),
    )
    rows = cur.fetchall()
    conn.close()

    results: List[Dict[str, Any]] = []
    for start_year, end_year, amount, currency in rows:
        results.append(
            {
                "start_year": start_year,
                "end_year": end_year,
                "amount": amount,
                "currency": currency,
            }
        )
    return results


# -----------------------------------------------------------------------------
# Tool 2
# -----------------------------------------------------------------------------

def calculate_average_annual(amount: float, start_year: int, end_year: int) -> float:
    """Given a total amount covering multiple years, compute the yearly average.

    Rounds the result to two decimals to match typical financial-report precision.
    """
    num_years = end_year - start_year + 1
    if num_years <= 0:
        raise ValueError("end_year must not precede start_year")
    return round(amount / num_years, 2)
