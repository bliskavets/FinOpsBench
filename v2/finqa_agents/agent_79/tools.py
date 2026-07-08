import sqlite3
from math import floor

DB_PATH = "synthetic_finance.db"  # All tools assume database is located here

# -----------------------------------------------------------------------------
# Helper (internal) – we do NOT expose this as a tool to the agent. It is used
# by the public tool wrappers below so that every tool remains a single, simple
# action from the agent’s perspective.
# -----------------------------------------------------------------------------

def _fetch_single_atoi(year: int) -> int:
    """Internal helper to fetch the ATOI value for a specific year from the
    financials table. Raises ValueError if the year is not found. """

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT atoi FROM financials WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No ATOI data for year {year}")
    return int(row[0])


# -----------------------------------------------------------------------------
# PUBLIC TOOLS – these are visible to the agent
# -----------------------------------------------------------------------------


def get_atoi_for_year(year: int) -> int:
    """Return the ATOI (after-tax operating income) figure for the specified
    fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2014).

    Returns
    -------
    int
        The ATOI value in millions of USD for the requested year.
    """
    return _fetch_single_atoi(year)


def calculate_difference(later_value: int, earlier_value: int) -> int:
    """Compute the arithmetic difference between two numeric values.

    Useful for finding the increase/decrease between two yearly figures.
    The result can be negative if the second argument is larger.
    """
    return later_value - earlier_value


def calculate_percentage_of_base(delta_value: int, base_value: int) -> float:
    """Return (delta_value / base_value) * 100, truncated to one decimal place.

    This mirrors typical financial reporting where figures are stated with
    a single decimal precision without rounding up (i.e., 7.79% becomes 7.7%).
    """
    if base_value == 0:
        raise ZeroDivisionError("Base value cannot be zero when computing percentage.")

    percentage = delta_value / base_value * 100.0
    truncated = floor(percentage * 10) / 10.0  # keep one decimal, truncate
    return truncated
