import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"  # Default path created by synthetic_db_generator.py


def _get_connection(db_path: str = DB_PATH):
    """Utility to obtain a SQLite connection (read-only)."""
    # The URI with mode=ro prevents accidental writes while tools are used.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1 : Fetch a single year revenue
# ---------------------------------------------------------------------------

def fetch_yearly_revenue(company_name: str, fiscal_year: int) -> int:
    """
    Return the revenue (in thousands of USD) for the given company and fiscal
    year. Raises ValueError if the revenue is not found.
    """
    query = (
        """
        SELECT is.revenue
        FROM income_statements AS is
        JOIN companies c ON c.id = is.company_id
        WHERE c.name = ? AND is.fiscal_year = ?
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name, fiscal_year))
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"Revenue for {company_name} in {fiscal_year} not found.")
        return int(row[0])


# ---------------------------------------------------------------------------
# Tool 2 : Compute percent change between two numeric values
# ---------------------------------------------------------------------------

def compute_percent_change(new_value: int, old_value: int, precision: int = 1) -> float:
    """
    Compute the percent change from old_value to new_value, rounded to the
    requested precision (default = 1 decimal place). The result is a float.
    Formula: ((new - old) / old) * 100
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change from a base of zero.")
    change = (new_value - old_value) / old_value * 100.0
    return round(change, precision)


# ---------------------------------------------------------------------------
# Additional helper (not strictly required for the shortest plan but available)
# ---------------------------------------------------------------------------

def list_available_fiscal_years(company_name: str) -> List[int]:
    """
    List all fiscal years for which income statement data exists for the given
    company, ordered ascending. Useful if the agent needs to discover which
    years are present before fetching specific revenues.
    """
    query = (
        """
        SELECT fiscal_year FROM income_statements is
        JOIN companies c ON c.id = is.company_id
        WHERE c.name = ?
        ORDER BY fiscal_year
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name,))
        return [int(row[0]) for row in cur.fetchall()]