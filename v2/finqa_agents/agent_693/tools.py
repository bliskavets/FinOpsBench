import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

########################################
# Helper (internal – not exposed as a tool)
########################################

def _fetch_single_value(query: str, params: tuple):
    """Internal helper to fetch a single value from the database (ensures exactly one row)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for parameters: %s" % (params,))
    return row[0]

########################################
# Public tools
########################################

def get_statutory_capital_surplus(region: str, year: int) -> float:
    """
    Retrieve the statutory capital and surplus (in millions of USD) for the given
    subsidiary region and fiscal year.
    Example use-case: find out how much capital Bermuda subsidiaries held in 2009.
    """
    query = (
        "SELECT statutory_capital_surplus FROM subsidiary_financials "
        "WHERE subsidiary_region = ? AND fiscal_year = ?"
    )
    return _fetch_single_value(query, (region, year))


def get_statutory_net_income(region: str, year: int) -> float:
    """
    Retrieve the statutory net income (in millions of USD) for the given
    subsidiary region and fiscal year.
    Example use-case: discover Bermuda subsidiaries' net income for 2009.
    """
    query = (
        "SELECT statutory_net_income FROM subsidiary_financials "
        "WHERE subsidiary_region = ? AND fiscal_year = ?"
    )
    return _fetch_single_value(query, (region, year))


def compute_income_to_capital_ratio(net_income: float, capital_surplus: float, as_string: bool = True):
    """
    Compute the income-to-capital ratio given net income and capital surplus.
    If `as_string` is True (default) the result is formatted as a percentage string
    rounded to one decimal place (e.g., "26.6%"), otherwise the raw float value
    representing the percentage is returned (e.g., 26.6).
    """
    if capital_surplus == 0:
        raise ZeroDivisionError("Capital surplus is zero – ratio undefined.")
    ratio = round((net_income / capital_surplus) * 100, 1)
    if as_string:
        # Format without trailing .0 if unnecessary
        return f"{int(ratio) if ratio.is_integer() else ratio}%"
    return ratio
