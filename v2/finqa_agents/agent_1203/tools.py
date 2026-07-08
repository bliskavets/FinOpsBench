import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# -----------------------
# Helper (not exposed as tool)
# -----------------------

def _fetch_amount(obligation_type: str) -> Optional[float]:
    """Return the recorded total amount (in millions) for the given obligation type.
    If the obligation type is not found, returns None.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_amount_mln
              FROM contractual_obligations
             WHERE LOWER(obligation_type) = LOWER(?)
            """,
            (obligation_type,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])
    finally:
        conn.close()

# -----------------------
# Public tools            
# -----------------------

def get_contractual_obligation_total(obligation_type: str) -> float:
    """Return the total amount (in millions) associated with a specific contractual obligation.

    Example:
        >>> get_contractual_obligation_total("operating leases")
        72.6
    """
    result = _fetch_amount(obligation_type)
    if result is None:
        raise ValueError(f"Obligation type '{obligation_type}' not found in database")
    return result


def get_total_contractual_cash_obligations() -> float:
    """Return the overall total of contractual cash obligations (in millions)."""
    result = _fetch_amount("total contractual cash obligations")
    if result is None:
        raise ValueError("Total contractual cash obligations not found in database")
    return result


def calculate_percentage(part: float, whole: float, decimals: int = 2) -> float:
    """Compute `part` as a percentage of `whole`.

    Arguments
    ---------
    part     : numerator value (e.g., operating leases amount)
    whole    : denominator value (e.g., total contractual cash obligations)
    decimals : number of decimal places to round the percentage to (default: 2)

    Returns
    -------
    float – percentage value rounded to the requested decimal positions.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a whole equal to 0.")
    percentage = (part / whole) * 100.0
    return round(percentage, decimals)
