import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path; tests may monkey-patch via sqlite3.connect override

# -----------------------------------------------------------------------------
# Helper (internal) – NOT exposed to the agent directly
# -----------------------------------------------------------------------------

def _fetch_single(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a SELECT returning a single float cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# -----------------------------------------------------------------------------
# Public tools (exposed to the agent)
# -----------------------------------------------------------------------------

def get_uncertain_tax_balance_start(year: int) -> float:
    """
    Retrieve the balance at January 1 (beginning of year) for the company’s
    uncertain tax positions for a specific *year*.  The number is returned in
    millions of U.S. dollars.

    Example:
        >>> get_uncertain_tax_balance_start(2015)
        191.0
    """
    query = """
        SELECT balance_at_january_1
        FROM uncertain_tax_positions
        WHERE year = ?
    """
    result = _fetch_single(query, (year,))
    if result is None:
        raise ValueError(f"No record for year {year} in uncertain_tax_positions table.")
    return float(result)

def get_uncertain_tax_balance_end(year: int) -> float:
    """
    Retrieve the balance at December 31 (end of year) for the company’s
    uncertain tax positions for a specific *year*.  The number is returned in
    millions of U.S. dollars.

    Example:
        >>> get_uncertain_tax_balance_end(2015)
        218.0
    """
    query = """
        SELECT balance_at_december_31
        FROM uncertain_tax_positions
        WHERE year = ?
    """
    result = _fetch_single(query, (year,))
    if result is None:
        raise ValueError(f"No record for year {year} in uncertain_tax_positions table.")
    return float(result)

def list_available_years() -> list:
    """
    Return a list of all years for which uncertain-tax-position data exists in
    the database.  This tool can help an agent discover what input years are
    valid before querying for specific balances.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM uncertain_tax_positions ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
