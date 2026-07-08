import sqlite3
from typing import List, Tuple

# All tools use the same local SQLite DB that is created by synthetic_db_generator.py
DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple = ()):
    """Utility: run a query and return the first column of the first row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results – check input arguments.")
        return row[0]


# ---------------------------------------------------------------------------
#                Domain-focused helper tools available to the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """
    Return a list of years that are present in the fuel statistics database.
    This can help the agent discover which years can be queried further.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT year FROM fuel_stats ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def get_aircraft_fuel_expense(year: int) -> float:
    """
    Retrieve the aircraft fuel expense (in USD millions) for the specified year.
    Example use-case: determine how much was spent on fuel in 2017.
    """
    query = "SELECT fuel_expense_mil FROM fuel_stats WHERE year = ?;"
    return float(_fetch_one(query, (year,)))


def get_fuel_cost_share_of_operating_expenses(year: int) -> float:
    """
    Retrieve the percentage that aircraft fuel expense represented of total
    operating expenses for the given year. Value is a percentage number, e.g. 19.6.
    """
    query = "SELECT fuel_percent_of_opexp FROM fuel_stats WHERE year = ?;"
    return float(_fetch_one(query, (year,)))


def compute_total_operating_expenses(fuel_expense_mil: float, fuel_share_pct: float) -> float:
    """
    Compute total operating expenses (in USD millions) from (i) the absolute fuel
    expense and (ii) what percentage of total expenses that fuel expense
    represents. Formula used:
        total_oper_exp = fuel_expense / (fuel_share_pct / 100)
    The result is returned as a float. The caller may choose to round/format.
    """
    if fuel_share_pct == 0:
        raise ValueError("Fuel share percentage cannot be zero when computing operating expenses.")
    return fuel_expense_mil / (fuel_share_pct / 100.0)
