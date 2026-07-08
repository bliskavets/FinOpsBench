import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###########################
# Low-level DB accessor  ###
###########################

def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # Even though we expose a connection internally, we NEVER expose it to the agent.
    # This helper is kept private (name starts with an underscore) and is **not** a tool.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

#################################
# Public tools for the agent   ##
#################################

def fetch_total_recurring_capex(year: int) -> int:
    """Return the total recurring capital expenditures (in thousands of dollars) for the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2006).

    Returns
    -------
    int
        Total recurring capital expenditures for the year (same units as stored in the DB).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total
            FROM capital_expenditures
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year {year}")
        return row[0]


def calculate_percentage_change(old_value: int | float, new_value: int | float) -> str:
    """Compute the percent change between two numeric values and return it formatted with one decimal place and a percent sign.

    Parameters
    ----------
    old_value : int | float
        Baseline value (denominator).
    new_value : int | float
        New value (numerator).

    Returns
    -------
    str
        Percent change formatted like "3.5%" (one decimal place).
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero for percent change calculation")
    pct = (new_value - old_value) / old_value * 100
    return f"{pct:.1f}%"