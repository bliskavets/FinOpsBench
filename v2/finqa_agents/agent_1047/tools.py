import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path for the synthetic DB

# -----------------------------------------------------------------------------
# Helper (internal) function
# -----------------------------------------------------------------------------

def _run_query(query: str, params: tuple = ()):  # noqa: D401
    """Execute a read-only SQL query against the synthetic database and
    return all fetched rows.
    The helper is **not** exposed to the agent – real tools are defined below.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# -----------------------------------------------------------------------------
# Public tools to be consumed by an agent / correct_plan.
# Each tool has a human-readable name & docstring that explains its purpose.
# -----------------------------------------------------------------------------

def list_company_fiscal_years(company: str) -> List[int]:
    """Return a sorted list of fiscal-year-end numbers (e.g. 2008, 2009 …)
    for which cumulative shareholder-return data is available for *company*.
    Example usage:
        years = list_company_fiscal_years("apple inc.")  # [2008, 2009, …, 2013]
    """
    rows = _run_query(
        """
        SELECT fiscal_year_end
          FROM yearly_cumulative_return
         WHERE lower(company) = lower(?)
         ORDER BY fiscal_year_end ASC;
        """,
        (company,),
    )
    return [y[0] for y in rows]


def get_company_cumulative_value(company: str, fiscal_year_end: int) -> float:
    """Return the *cumulative dollar value* of $100 invested on 9/30/08 in
    *company*'s stock at the given fiscal year-end.
    Raises a ValueError if the data point is missing.
    """
    rows = _run_query(
        """
        SELECT cumulative_value
          FROM yearly_cumulative_return
         WHERE lower(company) = lower(?)
           AND fiscal_year_end = ?;
        """,
        (company, fiscal_year_end),
    )
    if not rows:
        raise ValueError(f"No data for {company!r} in fiscal year {fiscal_year_end}.")
    return rows[0][0]


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Given a *start_value* and an *end_value*, compute the percentage change
    rounded to the nearest whole percent.
    The formula used is `(end - start) / start * 100`.
    Example: start=100, end=431 -> 331.0
    """
    if start_value == 0:
        raise ValueError("start_value must be non-zero to compute percentage change.")
    return round((end_value - start_value) / start_value * 100, 0)
