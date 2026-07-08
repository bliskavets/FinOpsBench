import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Every tool assumes the database was already generated under this name

##############################
# Helper (internal) function #
##############################

def _fetch_single_value(query: str, params: tuple):
    """Internal helper: execute a SELECT that is expected to return a single cell."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results – please verify the input parameters.")
        return row[0]

########################################
# Public tools – exposed to the agent  #
########################################

def list_available_year_labels() -> List[str]:
    """Return all `year` labels stored in the fuel statistics table.
    This can help an agent discover how years are represented (e.g. '2013 ( a )')."""
    query = "SELECT year FROM fuel_stats ORDER BY year;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [row[0] for row in cur.fetchall()]


def get_aircraft_fuel_expense(year_keyword: str) -> float:
    """Given a string that identifies a year (e.g. '2013'), return the aircraft fuel expense
    for the matching row (in millions of USD). Matching is performed with a SQL
    `LIKE` search so passing just '2013' will match the label '2013 ( a )'."""
    query = "SELECT fuel_expense FROM fuel_stats WHERE year LIKE ?;"
    return float(_fetch_single_value(query, (f"%{year_keyword}%",)))


def get_fuel_share_of_total(year_keyword: str) -> float:
    """Given a string that identifies a year (e.g. '2013'), return the percentage share
    (e.g. 35.4 meaning 35.4%) that aircraft fuel expense represented of the total
    mainline operating expenses for that year."""
    query = "SELECT pct_of_total FROM fuel_stats WHERE year LIKE ?;"
    return float(_fetch_single_value(query, (f"%{year_keyword}%",)))


def calculate_total_operating_expenses(fuel_expense: float, fuel_share_percent: float) -> int:
    """Compute total mainline operating expenses (in millions USD) from:  
    - fuel_expense: aircraft fuel cost (millions USD)  
    - fuel_share_percent: percentage that fuel represents of the total (e.g. 35.4 for 35.4%)

    Returns the result rounded to the nearest integer, because the reported
    numbers in the scenario were given in whole millions."""
    if fuel_share_percent == 0:
        raise ValueError("Fuel share percent cannot be zero.")
    total = fuel_expense / (fuel_share_percent / 100.0)
    return int(round(total))