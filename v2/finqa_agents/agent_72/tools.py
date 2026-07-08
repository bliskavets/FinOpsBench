import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # the tests will always generate the DB with this name

############################
# Low-level DB accessor    #
############################

def _query_scalar(sql: str, params: tuple) -> Optional[float]:
    """Internal helper – executes a query that is expected to return a single
    scalar value (or None).  This function is *not* meant to be exposed as a
    tool – real agents will only see the higher-level wrappers defined below.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

#############################################
# Public tools available to the agent model #
#############################################

def get_operating_profit(segment: str, year: int) -> float:
    """Return the operating profit (in millions) for the requested business
    segment and fiscal year.

    Example usage:
        profit_2012 = get_operating_profit("MST", 2012)
    """
    sql = (
        "SELECT operating_profit FROM financials "
        "WHERE segment = ? AND year = ?;"
    )
    result = _query_scalar(sql, (segment, year))
    if result is None:
        raise ValueError(f"No operating profit found for segment='{segment}', year={year}")
    return float(result)

def compute_growth_rate(current_value: float, previous_value: float) -> str:
    """Compute the growth rate (percentage) between *previous_value* and
    *current_value* and return it as a string rounded to one decimal place,
    appended with a percent sign.  The formula used is

        (current - previous) / previous * 100

    Example:
        rate = compute_growth_rate(737, 645)  # -> '14.3%'
    """
    if previous_value == 0:
        raise ValueError("previous_value cannot be zero when calculating growth rate")
    rate = (current_value - previous_value) / previous_value * 100
    return f"{round(rate, 1)}%"

#############################################
# Additional (distractor) tools              #
#############################################

def get_net_sales(segment: str, year: int) -> float:
    """Return the net sales (in millions) for the requested business segment and year.
    This tool is *not* needed to answer the specific question but is available to
    reflect a more realistic analyst toolbox.
    """
    sql = "SELECT net_sales FROM financials WHERE segment = ? AND year = ?;"
    result = _query_scalar(sql, (segment, year))
    if result is None:
        raise ValueError(f"No net sales found for segment='{segment}', year={year}")
    return float(result)

def get_backlog_year_end(segment: str, year: int) -> float:
    """Return the backlog at year-end (in millions) for the segment and year.  A distractor tool.
    """
    sql = "SELECT backlog_year_end FROM financials WHERE segment = ? AND year = ?;"
    result = _query_scalar(sql, (segment, year))
    if result is None:
        raise ValueError(f"No backlog figure found for segment='{segment}', year={year}")
    return float(result)
