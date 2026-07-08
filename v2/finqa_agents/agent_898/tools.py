import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location where the generator stores the file

###############################
# Helper – internal use only #
###############################

def _fetch_single_value(query: str, params: tuple):
    """Execute a SQL query that is expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the synthetic database")
    return row[0]

#####################
# Exposed  Tooling  #
#####################

def get_segment_revenue(year: int, segment: str) -> float:
    """
    Retrieve the revenue (in millions) for the specified reporting segment and year.
    Example: get_segment_revenue(2017, "gfs") -> 4138
    """
    query = """
        SELECT revenue_mn FROM segment_revenues
        WHERE lower(segment)=lower(?) AND year=?
    """
    return _fetch_single_value(query, (segment, year))


def get_total_consolidated_revenue(year: int) -> float:
    """
    Retrieve the total consolidated revenues (in millions) for the given year.
    Example: get_total_consolidated_revenue(2017) -> 9123
    """
    return get_segment_revenue(year, "total_consolidated_revenues")


def calculate_percentage(part: float, whole: float, rounded: bool = True) -> str:
    """
    Calculate the percentage that `part` represents of `whole`.
    When `rounded` is True (default) the value is rounded to the nearest whole number and
    a percent sign is appended, e.g., 45%.
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage with a denominator of zero.")
    perc = (part / whole) * 100
    return f"{round(perc)}%" if rounded else f"{perc}"


# A registry of the functions so that agent builders can automatically discover them
AVAILABLE_TOOLS: List = [
    get_segment_revenue,
    get_total_consolidated_revenue,
    calculate_percentage,
]