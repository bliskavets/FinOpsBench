import sqlite3
from typing import Optional, List

"""
Augmented set of helper tools for the synthetic finance database
---------------------------------------------------------------
These tools provide *step-wise* access to the information an agent needs in
order to answer this question:
    "How often did the firm post gains exceeding $200 million in 2012?"

They are purposely designed so that the answer cannot be fetched in a single
call.  Instead, an agent has to:
  1. Map the human‐readable company name to an internal company_id
  2. Map the calendar year to a year_id
  3. Map the monetary threshold (200) to a threshold_id
  4. Retrieve the relevant numerators & denominators
  5. Combine the figures into a percentage string

A handful of *distractor* tools are also exposed.  They return valid data that
is **irrelevant** to the question and may mislead naïve strategies.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Run a query that should yield a single integer cell and return it."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Core dimension-lookup tools (1 hop each)
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """
    Translate a human company name into its internal *company_id*.

    Example:
        >>> get_company_id("JPMorgan Chase & Co.")
        1
    """
    query = "SELECT id FROM companies WHERE name = ?"
    value = _fetch_single_value(query, (company_name,))
    if value is None:
        raise ValueError("Unknown company name provided.")
    return int(value)


def get_year_id(year: int) -> int:
    """Return the surrogate key (year_id) for a calendar year such as 2012."""
    query = "SELECT id FROM fiscal_years WHERE year = ?"
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError("Year not present in fiscal_years table.")
    return int(value)


def get_threshold_id(threshold_millions: int) -> int:
    """Return the internal key for a gain threshold (given in millions USD)."""
    query = "SELECT id FROM gain_thresholds WHERE threshold_millions = ?"
    value = _fetch_single_value(query, (threshold_millions,))
    if value is None:
        raise ValueError("Threshold not present in gain_thresholds table.")
    return int(value)


# ---------------------------------------------------------------------------
# Fact-table access tools (require IDs, hence multi-hop usage)
# ---------------------------------------------------------------------------

def get_total_trading_days_by_ids(company_id: int, year_id: int) -> int:
    """
    Given (*company_id*, *year_id*), return the recorded number of total
    trading days for that pair.
    """
    query = (
        "SELECT total_trading_days FROM trading_statistics "
        "WHERE company_id = ? AND year_id = ?"
    )
    value = _fetch_single_value(query, (company_id, year_id))
    if value is None:
        raise ValueError("No trading statistics for the provided IDs.")
    return int(value)


def get_gain_days_above_threshold_by_ids(
    company_id: int, year_id: int, threshold_id: int
) -> int:
    """
    Return the count of days in which market-risk related gains exceeded the
    given threshold for the specified (company, year) combination.
    """
    query = (
        "SELECT days_above_threshold FROM gain_statistics "
        "WHERE company_id = ? AND year_id = ? AND threshold_id = ?"
    )
    value = _fetch_single_value(query, (company_id, year_id, threshold_id))
    if value is None:
        raise ValueError("Gain statistics not found for the provided IDs.")
    return int(value)


# ---------------------------------------------------------------------------
# Computation helper (pure Python)
# ---------------------------------------------------------------------------

def calculate_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return a formatted percentage string such as '3.1%'."""
    if whole == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = (part / whole) * 100
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)


# ---------------------------------------------------------------------------
# -------------------------  Distractor tools  ------------------------------
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return an alphabetically sorted list of every company name in the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_department_names() -> List[str]:
    """Return the names of the corporate departments stored in the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM departments ORDER BY name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_daily_price(company_name: str, date: str) -> Optional[float]:
    """
    Fetch the *closing* price of the specified company on a given ISO date.
    This is **irrelevant** to the target question but may act as a red herring.
    """
    company_id = get_company_id(company_name)
    query = "SELECT close FROM daily_prices WHERE company_id = ? AND date = ?"
    return _fetch_single_value(query, (company_id, date))
