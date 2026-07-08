import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Helper / internal utilities (not meant to be exposed to the LLM directly)
# ---------------------------------------------------------------------------
_DB_FILE = "synthetic_finance.db"


def _fetch_one(query: str, params: Union[tuple, list] = ()) -> Union[float, int, None]:
    """Internal helper that executes *query* and returns the first column of the
    first row of the result, or ``None`` if no rows were returned.
    """
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_benefit_payment(year: int) -> float:
    """Return the benefit payment amount (in thousands) for the specified *year*.

    Example use-case: determine the benefit payment in 2011.
    """
    result = _fetch_one(
        "SELECT amount FROM benefit_payments WHERE year = ?;",
        (year, ),
    )
    if result is None:
        raise ValueError(f"No benefit payment data for year {year}.")
    return float(result)


def list_years_with_payments() -> List[int]:
    """Return a sorted list of all years for which benefit payment data exist."""
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM benefit_payments;")
        years = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return sorted(years)


def calculate_percent_growth(start_value: float, end_value: float) -> float:
    """Compute the percentage growth from *start_value* to *end_value*.

    The result is rounded to two decimal places. A convenience utility so that
    an agent does not have to implement the arithmetic logic in-prompt.
    """
    if start_value == 0:
        raise ValueError("Start value cannot be zero when calculating growth.")
    growth = (end_value - start_value) / start_value * 100.0
    return round(growth, 2)
