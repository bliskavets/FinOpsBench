import sqlite3
from typing import Tuple, Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def get_expense_movement(category: str, year: int) -> Dict[str, float]:
    """
    Retrieve the dollar and percent increase of a specific expense *for a given year*.

    Parameters
    ----------
    category : str
        Expense category key (e.g., "occupancy_facility_depreciation").
    year : int
        The fiscal year whose movement information (vs the prior year) is requested.

    Returns
    -------
    Dict[str, float]
        A dictionary with two keys:
            - "increase_mn": dollar increase in millions
            - "increase_pct": percent increase with respect to the *prior* year

    Example (synthetic data)
    ------------------------
    >>> get_expense_movement("occupancy_facility_depreciation", 2008)
    {'increase_mn': 18.0, 'increase_pct': 12.0}
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT increase_mn, increase_pct
        FROM expense_movements
        WHERE category = ? AND year = ?;
        """,
        (category, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No movement information found for category '{category}' in year {year}.")

    increase_mn, increase_pct = row
    return {"increase_mn": float(increase_mn), "increase_pct": float(increase_pct)}


def calculate_prior_year_amount(increase_mn: float, increase_pct: float) -> float:
    """
    Given an amount of increase (in millions) and the corresponding percent increase
    versus the prior year, compute the *prior* year's amount.

    The relationship is:
        increase_mn = prior_year_amount * (increase_pct / 100)
    Therefore:
        prior_year_amount = increase_mn / (increase_pct / 100)

    Parameters
    ----------
    increase_mn : float
        Dollar increase in millions (e.g., 18.0).
    increase_pct : float
        Percent increase relative to the prior year (e.g., 12.0 for 12%).

    Returns
    -------
    float
        Prior year's amount in millions.
    """
    if increase_pct == 0:
        raise ZeroDivisionError("Percentage increase cannot be zero when computing prior-year amount.")

    prior_amount = increase_mn / (increase_pct / 100.0)
    return prior_amount
