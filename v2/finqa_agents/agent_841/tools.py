import sqlite3
from functools import lru_cache
from typing import Union

DB_PATH = "synthetic_finance.db"  # default name used by the generator


def _fetch_single_value(query: str, params: tuple) -> Union[float, None]:
    """Helper that runs a SQL query expected to return a single numeric cell."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return None if row is None else row[0]


@lru_cache(maxsize=None)
def get_commercial_paper_balance(year: int) -> float:
    """
    Return the outstanding commercial–paper balance (in billions of USD)
    recorded on **31-December** of the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2008)

    Returns
    -------
    float
        Balance in billions.  Raises ``ValueError`` if no data is found.
    """
    balance = _fetch_single_value(
        """
        SELECT balance_billion
        FROM commercial_paper_outstanding
        WHERE report_date = ?
        """,
        (f"{year}-12-31",),
    )
    if balance is None:
        raise ValueError(f"No commercial-paper balance found for {year}-12-31")
    return balance


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute the percentage change from *old_value* to *new_value*.

    Formula::

        pct = (new - old) / old * 100

    The returned figure is **not rounded**; callers can format/round as desired.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0
