import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

############################
# Low-level internal helper
############################

def _fetch_amount(year: int, category: str, db_path: str = DB_PATH) -> Optional[float]:
    """Internal helper that retrieves the amount for a given (year, category).
    Returns None if no record exists.
    This function is NOT exposed to the agent directly.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM contingent_acquisition_payments
        WHERE year = ? AND category = ?
        """,
        (year, category),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

############################
# Public tools (visible to the agent)
############################

def get_deferred_acquisition_payment(year: int) -> float:
    """Return the deferred acquisition payments (in millions USD) for the specified year.
    Example: get_deferred_acquisition_payment(2013) -> 26.0
    """
    result = _fetch_amount(year, "deferred_acquisition_payments")
    if result is None:
        raise ValueError(f"No deferred acquisition payment record for year {year}")
    return float(result)

def get_total_post_compensation(year: int) -> float:
    """Return the final total contingent acquisition obligation amount after compensation adjustments (in millions USD) for the specified year.
    This corresponds to the row labelled simply as `total` in the disclosure table.
    Example: get_total_post_compensation(2013) -> 45.8
    """
    result = _fetch_amount(year, "total")
    if result is None:
        raise ValueError(f"No total post-compensation record for year {year}")
    return float(result)

def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Compute `part / whole * 100` and return it formatted as a percentage string
    rounded to the requested number of decimal places.
    Example: compute_percentage(26.0, 45.8, 1) -> '56.8%'
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage")
    pct_value = round((part / whole) * 100, decimals)
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(pct_value)