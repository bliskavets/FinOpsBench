import sqlite3
from pathlib import Path
from typing import Union

DB_PATH = Path("synthetic_finance.db")

#######################################################################
# Low-level helper (internal use only – not exposed as a tool)
#######################################################################

def _query_single_value(query: str, params: tuple = ()) -> Union[float, int]:
    """Internal helper that executes a SQL query expected to return a single
    scalar value (first column of the first row). It opens the database in a
    context manager so every public tool remains stateless.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        if row is None:
            raise ValueError("Query returned no rows – please check the input parameters.")
        return row[0]

#######################################################################
# Public tools available for the agent
#######################################################################

def get_segment_operating_income(segment_name: str, year: int) -> float:
    """Return the operating income (in thousands of dollars) for a given
    business segment and year.

    Example: get_segment_operating_income("north america", 2016) -> 408424.0
    """
    value = _query_single_value(
        """
        SELECT operating_income_thousands
        FROM segment_operating_income
        WHERE lower(segment) = lower(?) AND year = ?
        """,
        (segment_name, year),
    )
    return float(value)


def get_total_operating_income(year: int) -> float:
    """Return the consolidated total operating income (in thousands of dollars)
    for the specified year.

    Example: get_total_operating_income(2016) -> 417471.0
    """
    value = _query_single_value(
        """
        SELECT total_income_thousands
        FROM total_operating_income
        WHERE year = ?
        """,
        (year,),
    )
    return float(value)


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Utility function that returns the percentage `part / whole * 100` formatted
    as a string with the requested number of decimal places followed by the
    percent sign.  This is intentionally provided as a separate tool so that
    an agent needs an additional step to obtain the final answer.

    Example: calculate_percentage(50, 200, 1) -> "25.0%"
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    pct = (part / whole) * 100
    fmt = f"{{pct:.{decimals}f}}%"
    return fmt.format(pct=pct)
