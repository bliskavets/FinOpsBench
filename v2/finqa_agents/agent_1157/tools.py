import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _fetch_one(query: str, params: tuple) -> Union[float, int]:
    """Run a SELECT that is expected to return a single scalar value."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No data found for parameters %s" % (params,))
    return row[0]

###############################################################################
# Public tool functions                                                         
###############################################################################

def get_cash_collateral_received_millions(report_date: str) -> float:
    """Return the amount of CASH collateral *received* on the given date.

    The figure is expressed in **millions** of U.S. dollars (USD).
    Example: For 2009-12-31 the function returns 65468.0 (i.e. USD 65.468 bn)."""
    query = (
        "SELECT amount_millions FROM cash_collateral "
        "WHERE report_date = ? AND direction = 'received'"
    )
    return float(_fetch_one(query, (report_date,)))


def get_liquid_securities_collateral_received_billions(report_date: str) -> float:
    """Return LIQUID-SECURITIES collateral *received* on the given date.

    The figure is expressed in **billions** of U.S. dollars (USD).
    Example: For 2009-12-31 the function returns 15.5."""
    query = (
        "SELECT amount_billion FROM liquid_securities_collateral "
        "WHERE report_date = ? AND direction = 'received'"
    )
    return float(_fetch_one(query, (report_date,)))


def millions_to_billions(amount_mn: float) -> float:
    """Convert a monetary amount from *millions* to *billions* (1 000 mn = 1 bn)."""
    return amount_mn / 1_000.0


def billions_to_dollars(amount_bn: float) -> int:
    """Convert a monetary amount from *billions* to *whole* U.S. dollars.

    The return value is an *integer* number of dollars (rounded to the 
    nearest whole dollar)."""
    return int(round(amount_bn * 1_000_000_000))