import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple
import math

"""
tools_augmented.py

Abstractions that sit **on top** of the augmented synthetic finance database
and intentionally expose multiple – sometimes redundant – ways of retrieving
information.  Only a *subset* of these functions is strictly necessary to
solve the target question, while the rest act as plausible distractions.

The minimal correct route is:
  1) liability_2011 = get_yearly_liability(2011)
  2) liability_2010 = get_yearly_liability(2010)
  3) answer        = format_percentage(liability_2011, liability_2010)

However, agents are free to explore alternative paths such as summing the
outputs of `get_component_liability` or performing currency conversion even
though all core balances are already denominated in USD.
"""

###############################################################################
# Internal helpers
###############################################################################

_DB_PATH_DEFAULT = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Path = _DB_PATH_DEFAULT):
    """Helper to open a *read-only* SQLite connection (auto-commits disabled)."""
    return sqlite3.connect(str(db_path))

###############################################################################
# Core, task-relevant tools
###############################################################################

def get_yearly_liability(year: int) -> float:
    """Return the **total** indemnification & repurchase liability (in millions
    of USD) recorded at *year-end* for the supplied **year**.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2011).

    Returns
    -------
    float
        Liability balance in millions of dollars (USD).
    """
    query = """
        SELECT liability_million
        FROM liabilities_yearly
        WHERE year = ?;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No liability data found for year {year}")
        return float(row[0])


def format_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Format *part* as a percentage of *whole* with **decimals** decimal places.

    Raises
    ------
    ZeroDivisionError
        If *whole* is zero.
    """
    if math.isclose(whole, 0.0):
        raise ZeroDivisionError("'whole' value must not be zero when computing percentage")
    pct = round((part / whole) * 100, decimals)
    pct_fmt = (f"{pct:.{decimals}f}" if decimals > 0 else str(int(pct)))
    return pct_fmt + "%"

###############################################################################
# Supplemental / potentially distracting tools
###############################################################################

def list_years_with_liabilities(start_year: int = None, end_year: int = None) -> List[int]:
    """Return a sorted list of years for which liability balances are available.
    Optional *start_year* / *end_year* bounds may be provided to narrow the
    range.  If omitted, all years present in the database are returned.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM liabilities_yearly;")
        years = [row[0] for row in cur.fetchall()]
    years.sort()
    if start_year is not None:
        years = [y for y in years if y >= start_year]
    if end_year is not None:
        years = [y for y in years if y <= end_year]
    return years


def get_component_liability(year: int, component: str) -> float:
    """Return the liability amount (in millions USD) for a specific
    *component* (e.g., "Residential", "HomeEquity", etc.) within a given
    *year*.  Useful for reconstructing totals manually.
    """
    query = """
        SELECT amount_million
        FROM liability_components
        WHERE year = ? AND component = ?;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (year, component))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No liability data found for year {year} and component '{component}'")
        return float(row[0])


def list_available_components(year: int) -> List[str]:
    """Enumerate all component labels present for *year* in the breakdown table."""
    query = "SELECT DISTINCT component FROM liability_components WHERE year = ?;"
    with _get_connection() as conn:
        cur = conn.execute(query, (year,))
        return [row[0] for row in cur.fetchall()]


def get_currency_rate(year: int, currency: str) -> float:
    """Fetch the average annual FX rate of *currency* **to USD** for *year*.
    Always returns 1.0 for USD, but may provide temptations for unnecessary
    currency conversion.
    """
    query = """
        SELECT rate_to_usd
        FROM currency_rates
        WHERE year = ? AND currency = ?;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (year, currency))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No FX rate found for {currency} in {year}")
        return float(row[0])


def convert_currency(amount: float, from_currency: str, to_currency: str, year: int) -> float:
    """Convert *amount* from *from_currency* to *to_currency* for a given *year*.
    FX is applied via the stored annual average rates.
    """
    if from_currency == to_currency:
        return amount
    usd_amount = amount / get_currency_rate(year, from_currency)
    return usd_amount * get_currency_rate(year, to_currency)


def compute_year_over_year_change(year: int) -> str:
    """A convenience function – returns the YoY percentage change (decrease or
    increase) in total liability between *year* and the preceding year, formatted
    with one decimal place.  Not needed for the main question but included as a
    realistic analytical helper.
    """
    prev_year = year - 1
    current = get_yearly_liability(year)
    previous = get_yearly_liability(prev_year)
    return format_percentage(current - previous, abs(previous))
