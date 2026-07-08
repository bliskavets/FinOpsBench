import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # the evaluation harness will always create the DB at this path

# ----------------------------
# Low-level DB helper (internal)
# ----------------------------

def _run_query(sql: str, params: tuple = ()):  # noqa: D401 – simple helper
    """Execute *read-only* SQL query against the finance DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()

# ----------------------------
# Public tools
# ----------------------------

def get_latest_report_year():
    """Return the most recent fiscal year for which expense data exists (integer)."""
    row = _run_query("SELECT MAX(year) FROM expenses LIMIT 1;")[0]
    return row[0]


def get_expense_amount(year: int, category: str):
    """Return the expense amount (in millions USD) for a given category and year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2015).
    category : str
        Case-insensitive category name. Accepts substrings such as “legal” or “fdic”.
    """
    row = _run_query(
        """
        SELECT amount_mil
        FROM expenses
        WHERE year = ? AND lower(category) LIKE '%' || lower(?) || '%'
        LIMIT 1;
        """,
        (year, category),
    )
    if not row:
        raise ValueError(f"No expense found for year={year}, category='{category}'")
    return row[0]


def calculate_percentage(part: float, whole: float):
    """Compute *part as a percent of whole* rounded to one decimal place.

    Returns a string with trailing “%”, e.g. "41.3%"."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage – denominator is zero")
    return f"{(part / whole) * 100:.1f}%"

# ---------------------------------------------------------------------------
# The list of objects exposed as tools for the agentic runner. Each callable in
# this list will be wrapped by the agent framework and made available to the LLM.
# ---------------------------------------------------------------------------
__all__ = [
    "get_latest_report_year",
    "get_expense_amount",
    "calculate_percentage",
]