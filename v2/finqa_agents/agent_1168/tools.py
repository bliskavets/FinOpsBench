import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Tool helpers (NOT exposed to the agent)                                     #
###############################################################################

def _get_connection():
    """Return a fresh connection to the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Make sure the synthetic "
            "database has been generated before using the tools."
        )
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Public tools                                                                #
###############################################################################

def get_q4_2016_periods() -> List[str]:
    """Return all monthly periods that belong to the 4th quarter of 2016.

    The periods are returned as ISO strings (e.g. "2016-10", "2016-11", ...).
    The list is ordered chronologically.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT period FROM share_repurchases_q4_2016
        ORDER BY period
        """
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows

def get_share_repurchase_data(period: str) -> Tuple[float, float]:
    """Return (shares_purchased_thousands, average_price) for the given period.

    Parameters
    ----------
    period : str
        A period string returned by `get_q4_2016_periods()`, e.g. "2016-10".

    Returns
    -------
    (float, float)
        A tuple containing:
        1. shares repurchased (in thousands)
        2. average price paid per share (in USD)
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT shares_purchased_thousands, average_price
        FROM share_repurchases_q4_2016
        WHERE period = ?
        """,
        (period,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No repurchase data found for period '{period}'.")
    return float(row[0]), float(row[1])

def calculate_amount_spent(shares_thousands: float, average_price: float) -> float:
    """Calculate dollars (in thousands) spent for a given month.

    The calculation is a simple product:

        amount_spent_thousands = shares_purchased_thousands × average_price

    The function deliberately returns a *float* to preserve precision; callers
    can round or convert to int as needed.
    """
    return shares_thousands * average_price