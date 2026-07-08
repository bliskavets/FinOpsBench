import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Utility helpers (internal – not intended to be called by an agent directly)
# ---------------------------------------------------------------------------
_DB_FILE = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Return a connection to the local synthetic finance SQLite database."""
    return sqlite3.connect(_DB_FILE)


# ---------------------------------------------------------------------------
# Public tools – the functions below are exposed to the agent.
# ---------------------------------------------------------------------------

def list_reorganization_categories(year: int):
    """
    List every re-organization cost category recorded for the given year.

    Parameters
    ----------
    year : int
        The fiscal year to inspect.

    Returns
    -------
    list[str]
        A list containing the distinct cost categories (e.g. "professional fees").
    """
    query = """SELECT DISTINCT category FROM reorganization_items WHERE year = ?"""
    with _get_connection() as conn:
        rows = conn.execute(query, (year,)).fetchall()
    return [row[0] for row in rows]


def get_reorganization_amount(year: int, category: str):
    """
    Retrieve the dollar amount (in millions) booked for a specific re-organization
    cost category in the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2013).
    category : str
        The category whose amount should be returned (case insensitive match).

    Returns
    -------
    float | None
        The amount in millions of USD, or ``None`` if the category is absent.
    """
    query = """
        SELECT amount_millions
        FROM reorganization_items
        WHERE year = ? AND LOWER(category) = LOWER(?)
    """
    with _get_connection() as conn:
        row = conn.execute(query, (year, category)).fetchone()
    return row[0] if row else None


def calculate_percentage(part: float, whole: float):
    """
    Compute what percentage *part* represents of *whole* and return a formatted
    human-readable string rounded to one decimal place (e.g. "7.5%").

    This helper deliberately separates the mathematical operation from data
    retrieval so that an agent has to invoke it as an additional reasoning step.
    """
    if whole == 0:
        raise ValueError("The 'whole' parameter must be non-zero to compute a percentage.")
    percent_value = (part / whole) * 100
    return f"{percent_value:.1f}%"