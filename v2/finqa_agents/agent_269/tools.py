import os
import sqlite3
from typing import List, Dict

"""
Tools for accessing synthetic finance database (initial version)
----------------------------------------------------------------
These helper functions expose *just enough* information for an agent to be able
to solve the question "What is the variation of the adjusted effective tax
rate considering the years 2018-2019?" while hiding the underlying SQL layer.

Every function connects to the SQLite database defined by the environment
variable `SYNTHETIC_FINANCE_DB` (falls back to `synthetic_finance.db`).
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: tuple = ()):  # internal helper
    """Run a read-only query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_adjusted_effective_tax_rate(year: int) -> float:
    """Return the company’s adjusted effective tax rate for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2019).

    Returns
    -------
    float
        Tax rate expressed as a plain number (e.g., 19.4 for 19.4%). If the
        year is not present, an exception is raised.
    """
    rows = _query_db(
        "SELECT rate FROM adjusted_effective_tax_rate WHERE year = ?;", (year,)
    )
    if not rows:
        raise ValueError(f"Adjusted effective tax rate for year {year} not found.")
    return rows[0][0]


def list_years_with_adjusted_effective_tax_rate() -> List[int]:
    """List all years for which an adjusted effective tax rate is available."""
    rows = _query_db("SELECT year FROM adjusted_effective_tax_rate ORDER BY year;")
    return [r[0] for r in rows]


# A mapping that can be imported elsewhere if introspection of tools is needed
TOOLS: Dict[str, object] = {
    "get_adjusted_effective_tax_rate": get_adjusted_effective_tax_rate,
    "list_years_with_adjusted_effective_tax_rate": list_years_with_adjusted_effective_tax_rate,
}

__all__ = list(TOOLS.keys())