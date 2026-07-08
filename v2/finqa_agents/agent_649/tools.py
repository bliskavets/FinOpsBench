import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################################
# Helper (internal – not exposed as a tool)
############################################

def _fetch_single_value(query: str, params: Optional[tuple] = None) -> float:
    """Internal helper that runs a SELECT returning a single numeric value."""
    params = params or ()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        result = cur.fetchone()
        if result is None:
            raise RuntimeError("Query returned no rows – check parameters.")
        return float(result[0])

############################################
# Tools available to the agent
############################################

def get_total_commercial_commitments() -> float:
    """
    Return the *total* amount (in millions of dollars) of all commercial
    commitments outstanding.  The figure is extracted from the disclosure’s
    row labelled "total commercial commitments".
    """
    query = """
        SELECT total_millions
        FROM commercial_commitments
        WHERE LOWER(REPLACE(category, ' ', '')) = 'totalcommercialcommitments'
    """
    return _fetch_single_value(query)


def get_commitments_expiring_after_five_years() -> float:
    """
    Return the amount (in millions of dollars) of commitments that expire *after*
    the 5-year horizon (i.e., the bucket "exp_after_2019" in the synthetic DB).
    """
    query = """
        SELECT exp_after_2019
        FROM commercial_commitments
        WHERE LOWER(REPLACE(category, ' ', '')) = 'totalcommercialcommitments'
    """
    return _fetch_single_value(query)


def calculate_percentage(part: float, whole: float, decimal_places: int = 1) -> float:
    """
    Compute `part / whole * 100` and round the result to the desired number of
    decimal places (default: 1).
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing a percentage.")
    pct = (part / whole) * 100
    return round(pct, decimal_places)


def format_percentage(pct: float) -> str:
    """
    Format a numeric percentage according to typical financial-statement
    conventions: if the value is less than 1.0, omit the leading zero (e.g.,
    0.6 → ".6%"), otherwise keep the full number (e.g., 12.3 → "12.3%"),
    always appending the percent sign.
    """
    if pct < 1.0:
        # ensure one decimal place at minimum so that ".0%" does not appear
        formatted = f".{str(pct).split('.')[-1]}%"
    else:
        formatted = f"{pct}%"
    return formatted