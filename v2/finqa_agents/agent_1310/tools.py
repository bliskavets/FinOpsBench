import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None):
    """Return a connection to the synthetic finance database.

    A tiny internal helper – **not** exposed to the agent.  If *db_path* is
    omitted, the default location (synthetic_finance.db in the current working
    directory) is used.
    """
    return sqlite3.connect(db_path or DB_PATH)


# ---------------- Public tools available to the agent ---------------- #

def get_asbestos_case_count(year: int) -> int:
    """Return the total number of pending asbestos cases for the given *year*.

    Parameters
    ----------
    year : int
        Calendar year to query, e.g. ``2009``.

    Returns
    -------
    int
        Number of asbestos cases recorded as of 31-December of *year*.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT case_count FROM asbestos_cases WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No asbestos case data found for year {year}.")
        return row[0]


def get_asbestos_case_difference(start_year: int, end_year: int) -> int:
    """Return the numeric change in asbestos cases between *start_year* and *end_year*.

    The result is computed as *cases*\_end − *cases*\_start and can therefore
    be positive (increase) or negative (decline).
    """
    start_cases = get_asbestos_case_count(start_year)
    end_cases = get_asbestos_case_count(end_year)
    return end_cases - start_cases


def compute_percentage_change(original_value: int, new_value: int, decimals: int = 1) -> str:
    """Compute the percentage change from *original_value* to *new_value*.

    The result is formatted as a string with the requested number of *decimals*
    and a trailing percent sign, e.g. "-5.1%".
    """
    if original_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - original_value) / original_value * 100.0
    pct_rounded = round(pct, decimals)
    # The formatting keeps trailing zeros (e.g. 5.0%)
    return f"{pct_rounded:.{decimals}f}%"