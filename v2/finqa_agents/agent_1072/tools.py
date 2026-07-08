import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # All tools assume the DB will be generated at this path.

# ---------------------------------------------------------------------------
# Internal helper (not directly exposed as a tool)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the SQLite DB (shared among tools)."""
    # The uri mode with immutable=1 forces read-only which is safer for evaluation
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_available_years_for_capital_lease_obligations() -> List[int]:
    """Return all years for which capital lease obligation data is stored."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM capital_lease_obligations ORDER BY year DESC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_capital_lease_obligation_amount(year: int, unit: str = "thousands") -> Union[int, float]:
    """Return the capital lease obligation amount for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2011).
    unit : str, optional
        "thousands" (default) returns the raw value stored in the DB (thousands of dollars).
        "millions" converts the stored value to millions of dollars.

    Returns
    -------
    int | float
        Amount in the requested unit. If unit=="millions" the value may be float.
    """
    if unit not in {"thousands", "millions"}:
        raise ValueError("unit must be either 'thousands' or 'millions'")

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT amount_thousands FROM capital_lease_obligations WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No capital lease obligation data for year {year}")

    amount_thousands = row[0]
    if unit == "thousands":
        return amount_thousands
    else:  # "millions"
        return amount_thousands / 1000.0  # simple division


def convert_thousands_to_millions(amount_thousands: Union[int, float]) -> float:
    """Utility conversion: thousands of dollars => millions of dollars (float)"""
    return amount_thousands / 1000.0


def sum_amounts(amounts: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of a list of numeric amounts."""
    return sum(amounts)
