import sqlite3
from typing import List, Union

# Path to the SQLite database created by ``synthetic_db_generator.py``.
DB_PATH = "synthetic_finance.db"


def _run_query(query: str, params: Union[tuple, list] = ()):  # Helper – not exposed as a tool.
    """Internal helper that executes *query* with *params* and returns the first column of
    all resulting rows.

    We keep the helper extremely narrow so that every public-facing tool remains a simple
    wrapper around a single SQL statement, enforcing a clear abstraction barrier between
    an agent and the underlying data store.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Public tools – these are the only entry points an agent can call.
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list of fiscal years for which stock-based compensation data exists."""
    return _run_query("SELECT fiscal_year FROM stock_compensation ORDER BY fiscal_year DESC;")


def get_stock_compensation_expense(year: int) -> int:
    """Return the *pre-tax* stock-based compensation expense (in USD millions) for *year*."""
    result = _run_query(
        "SELECT compensation_expense FROM stock_compensation WHERE fiscal_year = ?;", (year,)
    )
    if not result:
        raise ValueError(f"No compensation data found for fiscal year {year}.")
    return result[0]


def get_income_tax_benefit(year: int) -> int:
    """Return the income-tax benefit (typically a negative number) linked to stock-based
    compensation for *year*."""
    result = _run_query(
        "SELECT income_tax_benefit FROM stock_compensation WHERE fiscal_year = ?;", (year,)
    )
    if not result:
        raise ValueError(f"No tax-benefit data found for fiscal year {year}.")
    return result[0]
