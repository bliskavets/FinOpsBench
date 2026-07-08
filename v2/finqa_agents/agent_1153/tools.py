import sqlite3
from pathlib import Path
from typing import List

# Path to the SQLite database that the synthetic_db_generator creates.
DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Create a read-only connection to the finance SQLite database."""
    # The URI trick with mode=ro prevents accidental writes from the tools layer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Core data-access tools (intended to be chained by an agent)
# -----------------------------------------------------------------------------

def get_available_revenue_years() -> List[int]:
    """Return a sorted list of years for which net-revenue data exist in the DB."""
    with _get_connection() as conn:
        cursor = conn.execute("SELECT year FROM net_revenue ORDER BY year;")
        return [row[0] for row in cursor.fetchall()]


def get_net_revenue(year: int) -> float:
    """Return the net revenue (in millions) for the specified year.

    Parameters
    ----------
    year : int
        Calendar year for which the net-revenue figure is requested.

    Returns
    -------
    float
        Net revenue expressed in millions of dollars.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT amount FROM net_revenue WHERE year = ?;", (year,)
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"No net-revenue record found for year {year}.")
        return float(row[0])


def compute_difference(later_value: float, earlier_value: float) -> float:
    """Compute the arithmetic difference between two numeric values.

    This helper intentionally performs *only* a subtraction so that an agent
    must combine multiple tool calls (data retrieval + math) to arrive at the
    final answer.
    """
    return later_value - earlier_value


# -----------------------------------------------------------------------------
# Presentation helper (optional; encourages an additional hop)
# -----------------------------------------------------------------------------

def format_one_decimal(value: float) -> str:
    """Return `value` rounded to a single decimal place as a string."""
    return f"{value:.1f}"