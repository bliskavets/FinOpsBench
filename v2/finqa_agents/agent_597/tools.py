import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Helper – internal use only (NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _get_single_value(query: str, params: tuple = ()) -> Union[float, None]:
    """Internal helper to fetch a single float value from the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# -----------------------------------------------------------------------------
# Public Tools (visible to the agent)
# -----------------------------------------------------------------------------

def fetch_debt_maturity_amount(year_label: str) -> float:
    """
    Retrieve the scheduled amount (in millions) of long-term debt and capital
    lease obligations that mature in a specific year.

    Parameters
    ----------
    year_label : str
        A year such as "2019" *exactly* as it appears in the company’s maturity
        schedule (case-insensitive).  For multi-year buckets, pass the complete
        label (e.g. "2021 and thereafter").

    Returns
    -------
    float
        The maturity amount for the requested bucket, expressed in millions of
        U.S. dollars.
    """
    query = """SELECT amount FROM maturities WHERE lower(year_label)=lower(?)"""
    value = _get_single_value(query, (year_label,))
    if value is None:
        raise ValueError(f"Unknown year label: {year_label}")
    return float(value)


def fetch_total_debt_maturities() -> float:
    """
    Return the *total* future maturities of long-term debt and capital lease
    obligations (in millions of U.S. dollars).
    """
    query = """SELECT amount FROM maturities WHERE lower(year_label)='total'"""
    value = _get_single_value(query)
    if value is None:
        raise RuntimeError("Total maturity row is missing from the database.")
    return float(value)


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """
    Convert a *part* and *whole* into a percentage string with the requested
    precision.

    Example
    -------
    >>> compute_percentage(2, 8)
    '25.0%'
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' value cannot be zero when computing percentage.")
    pct = round(part / whole * 100, decimals)
    # Format with trailing zeros preserved up to the specified decimals.
    pct_str = f"{pct:.{decimals}f}%" if decimals > 0 else f"{int(pct)}%"
    return pct_str
