import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Tools for querying the synthetic finance database
# ---------------------------------------------------------------------------
# The helper functions below provide SMALL, HUMAN-READABLE abstractions that an
# agent can combine to answer questions about operating expenses.  Each tool is
# purposely limited in scope so the agent must chain several calls together to
# reach the final answer.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple):
    """Internal helper. Executes a SELECT that returns a single row / column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for the given parameters")
        return row[0]


# ===========================================================================
# PUBLIC TOOLS (exposed to the agent)
# ===========================================================================

def get_operating_expense(category: str, year: int) -> float:
    """Return the operating expense (in millions) for the given cost category and fiscal year."""
    query = """
        SELECT amount_mn
        FROM operating_expenses
        WHERE category = ? AND year = ?
    """
    return _fetch_single_value(query, (category, year))


def get_operating_expense_change(category: str, base_year: int, compare_year: int) -> float:
    """Return the change in operating expense (compare_year minus base_year) for the specified category."""
    newer = get_operating_expense(category, compare_year)
    older = get_operating_expense(category, base_year)
    return newer - older


def calculate_percentage(part: float, whole: float) -> float:
    """Calculate what percentage `part` represents out of `whole` (returned as a float, NOT formatted)."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage")
    return (part / whole) * 100


def list_available_categories():
    """Return a list of all unique cost categories present in the database."""
    query = "SELECT DISTINCT category FROM operating_expenses"
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        return [row[0] for row in cur.fetchall()]
