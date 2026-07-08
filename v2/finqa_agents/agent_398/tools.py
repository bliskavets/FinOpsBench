import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path where synthetic_db_generator.py stores the database


def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Internal helper to run a read-only query against the finance DB and fetch a single row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Public Tools (these are the functions the agent will be allowed to call)
# ---------------------------------------------------------------------------

def find_company_id(company_name: str) -> Optional[int]:
    """Return the internal identifier of a company given its exact legal name. If the company
    is not found, returns None."""
    row = _fetch_one("SELECT id FROM companies WHERE name = ?", (company_name,))
    return row[0] if row else None


def get_net_revenue(company_id: int, year: int) -> Optional[float]:
    """Return the net revenue (in millions USD) for the specified company and year.
    If the information is missing, returns None."""
    row = _fetch_one(
        """
        SELECT amount FROM financial_metrics
        WHERE company_id = ? AND year = ? AND metric = 'net revenue'
        """,
        (company_id, year),
    )
    return row[0] if row else None


def calculate_growth_rate(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Compute the percentage growth rate between two numeric values.
    The result is returned as a human-readable string with the requested decimal precision
    followed by a percent sign (e.g., '7.9%')."""
    if previous_value == 0:
        raise ValueError("Previous value cannot be zero when calculating growth rate.")
    growth = (current_value - previous_value) / previous_value * 100
    format_string = f"{{:.{precision}f}}%"
    return format_string.format(growth)
