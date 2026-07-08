import sqlite3
import os
from typing import Union

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper: safe connection context manager
# ---------------------------------------------------------------------------
class _Conn:
    def __enter__(self):
        self.conn = sqlite3.connect(DB_PATH)
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()
        # propagate exceptions (return False)
        return False

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def get_net_revenue(year: int) -> float:
    """
    Return the company net revenue for a given *calendar* year, **in millions of
    dollars**.

    Parameters
    ----------
    year : int
        The fiscal year whose net revenue you want (e.g. ``2016``).

    Returns
    -------
    float
        Net revenue in millions of dollars.  Example: ``2438.4`` stands for
        USD 2,438,400,000.
    """
    with _Conn() as conn:
        cur = conn.execute(
            "SELECT value_million FROM net_revenue WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Net revenue for year {year} not found in database")
        return row[0]


def get_net_income_change(from_year: int, to_year: int) -> float:
    """
    Return the change in net income between *from_year* and *to_year*, expressed
    in **millions of dollars**.

    The value is defined as::

        delta = net_income_from_year - net_income_to_year

    A positive number therefore means an *increase* from *to_year* to
    *from_year*.

    Example
    -------
    ``get_net_income_change(2015, 2014)`` returns **0.6**, indicating that net
    income in 2015 was USD 0.6 million higher than in 2014.
    """
    comparison_key = f"{from_year}_vs_{to_year}"
    with _Conn() as conn:
        cur = conn.execute(
            "SELECT delta_million FROM net_income_changes WHERE comparison = ?;",
            (comparison_key,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Net-income change for comparison {comparison_key} not found in database"
            )
        return row[0]

# ---------------------------------------------------------------------------
# Public export list expected by smol-agents
# ---------------------------------------------------------------------------
__all__ = [
    "get_net_revenue",
    "get_net_income_change",
]