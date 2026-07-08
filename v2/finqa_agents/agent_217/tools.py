import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # All tools assume the DB is located here


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper that runs a SQL query expected to return a single cell.
    It opens the connection in read-only mode to avoid accidental writes.
    """
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for given parameters")
    return row[0]


# ======================================================
# Domain specific public tools
# ======================================================

def get_dilutive_share_equivalents_from_share_based_plans(fiscal_year: int) -> int:
    """Return the number (in thousands) of dilutive share equivalents that
    originated from share-based compensation plans for the requested fiscal year.
    Example usage:
        get_dilutive_share_equivalents_from_share_based_plans(2014)  # ➜ 4410
    """
    query = (
        "SELECT dilutive_share_equiv_from_sb_plans "
        "FROM eps_shares WHERE fiscal_year = ?"
    )
    return _fetch_single_value(query, (fiscal_year,))


def get_total_average_common_and_equivalent_shares_outstanding_assuming_dilution(
    fiscal_year: int,
) -> int:
    """Return the total average common and common equivalent shares outstanding
    (assuming dilution) for the specified fiscal year. The figure is expressed
    in thousands of shares, exactly as it appears in the source statement.
    Example usage:
        get_total_average_common_and_equivalent_shares_outstanding_assuming_dilution(2014)  # ➜ 197709
    """
    query = (
        "SELECT avg_common_and_equiv_shares_outstanding_diluted "
        "FROM eps_shares WHERE fiscal_year = ?"
    )
    return _fetch_single_value(query, (fiscal_year,))


# ======================================================
# Generic maths helper
# ======================================================

def ratio_to_percentage(numerator: Union[int, float], denominator: Union[int, float], decimals: int = 2) -> str:
    """Convert a ratio to a formatted percentage string with the requested number
    of decimal places. The caller is responsible for providing numbers expressed
    in consistent units (for example, both in thousands). Example:
        ratio_to_percentage(4410, 197709, 2)  # ➜ '2.23%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be 0 when computing a percentage.")
    pct = (numerator / denominator) * 100
    fmt = "{:0.%df%%}" % decimals  # create format string like '{:.2f%}'
    return fmt.format(pct)
