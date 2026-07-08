import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Tool 1: fetch dividend from consolidated subsidiaries for a given year
# -----------------------------------------------------------------------------

def get_dividend_from_subsidiaries(year: int, db_path: Optional[str] = None) -> float:
    """
    Return the cash dividends (in millions) received from consolidated
    subsidiaries for the requested fiscal *year*.
    The data are read from the synthetic_finance.db SQLite database.
    """
    path = db_path or DB_PATH
    query = """SELECT amount FROM cash_dividends WHERE year = ? AND source = 'subsidiaries'"""
    with sqlite3.connect(path) as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No subsidiaries dividend found for year {year}.")
        return float(row[0])

# -----------------------------------------------------------------------------
# Tool 2: fetch dividend from affiliates (equity-method) for a given year
# -----------------------------------------------------------------------------

def get_dividend_from_affiliates(year: int, db_path: Optional[str] = None) -> float:
    """
    Return the cash dividends (in millions) received from affiliates accounted
    for by the equity method for the requested fiscal *year*.
    """
    path = db_path or DB_PATH
    query = """SELECT amount FROM cash_dividends WHERE year = ? AND source = 'affiliates'"""
    with sqlite3.connect(path) as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No affiliates dividend found for year {year}.")
        return float(row[0])

# -----------------------------------------------------------------------------
# Tool 3: compute subsidiaries-to-affiliates ratio
# -----------------------------------------------------------------------------

def calculate_subsidiary_to_affiliate_ratio(subsidiary_dividend: float, affiliate_dividend: float, *, precision: int = 1) -> float:
    """
    Given the dividend amounts from subsidiaries and affiliates, compute the
    ratio (subsidiaries ÷ affiliates) and round it to the requested *precision*
    (number of decimal places).
    """
    if affiliate_dividend == 0:
        raise ZeroDivisionError("Affiliate dividend is zero; ratio undefined.")
    ratio = subsidiary_dividend / affiliate_dividend
    return round(ratio, precision)
