import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

# Internal helper -------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Utility to run a SELECT that is expected to return exactly one row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for given parameters")
    return row[0]

# Public tools ----------------------------------------------------------------

def list_available_periods() -> List[str]:
    """
    Return a list of all periods (e.g. '2010', '2011', 'thereafter', etc.)
    for which future minimum payments information is stored in the system.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT period FROM minimum_payments ORDER BY period")
    periods = [row[0] for row in cur.fetchall()]
    conn.close()
    return periods


def get_payment_component(period: str, component: str) -> int:
    """
    Retrieve the dollar amount (in whole USD) for a specific component of the
    future minimum payments table for a given period.

    Parameters
    ----------
    period : str
        The time period to look up (e.g. '2010'). You can discover valid
        values by calling `list_available_periods()`.
    component : str
        The column to retrieve. Accepted values are:
            - 'total'
            - 'capital_leases'
            - 'operating_leases'
            - 'sponsorship_lic_other'

    Returns
    -------
    int
        The amount in USD for the requested component and period.
    """
    valid_components = {
        'total',
        'capital_leases',
        'operating_leases',
        'sponsorship_lic_other',
    }
    if component not in valid_components:
        raise ValueError(f"Invalid component '{component}'. Must be one of {valid_components}.")

    value = _fetch_one(
        f"SELECT {component} FROM minimum_payments WHERE period = ?", (period,)
    )
    return int(value)

# A small registry helpful for agent frameworks ------------------------------

tools = [
    list_available_periods,
    get_payment_component,
]

__all__ = ["list_available_periods", "get_payment_component", "tools"]