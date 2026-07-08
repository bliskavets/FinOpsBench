import sqlite3
from typing import Optional, List

_DB_PATH = "synthetic_finance.db"  # default path that the build scripts will create


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility – runs a select query that is expected to return a single row with
    a single numeric column. Returns the value or None if no row exists.
    The underlying SQLite connection is hidden from the agent – they can only
    access the database through the public tool functions defined below.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Tool functions – these are the ONLY entry-points exposed to the agent.
# ---------------------------------------------------------------------------

def get_rd_expense_for_year(year: int) -> float:
    """Return the company’s Research & Development expense (in millions USD)
    for the specified fiscal year.

    Example usage:
        amount_2016 = get_rd_expense_for_year(2016)
    """
    value = _fetch_single_value(
        "SELECT amount_million FROM research_development_expense WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No R&D expense data found for year {year}.")
    return value


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The formula used is: (new - old)/old * 100.  A positive result means an
    increase; a negative result means a decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero – cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


# A small convenience tool that can help the agent explore the domain; not strictly
# necessary for the optimal plan but harmless and could be useful.

def list_available_rd_years() -> List[int]:
    """Return a sorted list of fiscal years for which R&D expense data exist."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM research_development_expense ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
