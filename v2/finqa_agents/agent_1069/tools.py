import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # All tools rely on this local sqlite file.


def _fetch_one(query: str, params: tuple):
    """Internal helper to fetch a single value from the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]


# ---------------------------------------------------------------------------
# Public-facing tools that an agent can call
# ---------------------------------------------------------------------------

def list_years_between(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive list of calendar years between *start_year* and *end_year*.

    This is a utility tool that helps an agent dynamically build the set of
    years for which it might need to fetch depreciation expenses.
    """
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")
    return list(range(start_year, end_year + 1))


def get_depreciation_expense(year: int) -> int:
    """Retrieve the depreciation expense (in millions USD) for a given fiscal *year*."""
    query = "SELECT expense FROM depreciation_expenses WHERE year = ?;"
    return _fetch_one(query, (year,))


def compute_total_amount(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer *amounts*."""
    return sum(amounts)


def bulk_fetch_depreciation_expenses(years: List[int]) -> Dict[int, int]:
    """Return a mapping *year -> depreciation expense* for every year in *years*.

    This tool wraps multiple `get_depreciation_expense` calls into one DB query
    for efficiency, but functionally it is equivalent to calling the primitive
    tool repeatedly.
    """
    if not years:
        return {}

    placeholders = ",".join(["?"] * len(years))
    query = f"SELECT year, expense FROM depreciation_expenses WHERE year IN ({placeholders});"

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, tuple(years))
        rows = cur.fetchall()

    if len(rows) != len(years):
        missing_years = set(years) - {r[0] for r in rows}
        raise ValueError(f"No depreciation data for years: {sorted(missing_years)}")

    return {year: expense for year, expense in rows}