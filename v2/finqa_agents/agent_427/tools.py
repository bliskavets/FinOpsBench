import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def get_transportation_storage_cost(year: int) -> float:
    """
    Retrieve the transportation & storage cost (in millions of dollars) for a
    given fiscal year.
    The function hides all SQL details from the caller and exposes a single
    numeric value.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cost_million
        FROM transportation_storage_costs
        WHERE year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No transportation & storage cost data found for year {year}.")
    return float(row[0])


def list_available_years() -> List[int]:
    """
    Return a list with all fiscal years for which transportation & storage cost
    information is available in the database. Sorted in ascending order.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year FROM transportation_storage_costs ORDER BY year
        """
    )
    years = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return years


def combine_costs(costs: List[float]) -> float:
    """
    Return the sum of multiple cost figures, rounded to one decimal place.
    This intentionally separates arithmetic from data-fetching so an agent
    needs at least two tool calls (fetch + combine) to obtain the answer.
    """
    return round(sum(costs), 1)