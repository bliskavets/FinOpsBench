import sqlite3
from typing import Optional

# Path to the SQLite DB that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper for internal use (NOT exposed as a tool).
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a SQL query expected to return a single (numeric) value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Exposed tools (to be consumed by an agent).
# ---------------------------------------------------------------------------

def get_capital_plan_total(year: int) -> float:
    """
    Retrieve the total capital plan for a given **year**.

    Args:
        year (int): Fiscal year of interest (e.g., 2015).

    Returns:
        float: Capital plan total expressed in **billions of dollars**.
    """
    query = "SELECT total_billions FROM capital_plan WHERE year = ?;"
    result = _fetch_single_value(query, (year,))
    if result is None:
        raise ValueError(f"No capital plan data found for year {year}.")
    return float(result)


def get_ptc_expenditure(year: int) -> float:
    """
    Retrieve the amount earmarked for Positive Train Control (PTC) expenditures
    within the capital plan for a given **year**.

    Args:
        year (int): Fiscal year of interest (e.g., 2015).

    Returns:
        float: PTC expenditure expressed in **millions of dollars**.
    """
    query = "SELECT ptc_millions FROM ptc_expenditures WHERE year = ?;"
    result = _fetch_single_value(query, (year,))
    if result is None:
        raise ValueError(f"No PTC expenditure data found for year {year}.")
    return float(result)


def list_available_years() -> list:
    """
    Provide a quick glimpse of which fiscal years are available in the current
    database. Useful for exploration.

    Returns:
        list[int]: Sorted list of years for which BOTH capital plan and PTC
        figures exist.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.year
        FROM capital_plan AS c
        INNER JOIN ptc_expenditures AS p ON c.year = p.year
        ORDER BY c.year;
        """
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years