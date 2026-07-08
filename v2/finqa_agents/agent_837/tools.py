import os
import sqlite3
from typing import List

DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")

def _fetch_goodwill_amount(company_name: str) -> int:
    """Internal helper that queries the goodwill amount for a given company name."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{DB_PATH}'. Make sure the synthetic DB was generated first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT goodwill_amount FROM acquisitions WHERE LOWER(company_name) = LOWER(?)",
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in acquisitions table.")
        return int(row[0])

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_all_acquired_companies() -> List[str]:
    """
    Return a list with the names of all companies present in the acquisitions table.
    This can be used by the agent to inspect what companies are available.
    """
    if not os.path.exists(DB_PATH):
        return []
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_name FROM acquisitions ORDER BY company_name ASC")
        return [r[0] for r in cur.fetchall()]


def get_firth_rixson_goodwill() -> int:
    """Return the goodwill amount (in $ millions) recognised for the Firth Rixson acquisition."""
    return _fetch_goodwill_amount("Firth Rixson")


def get_rti_goodwill() -> int:
    """Return the goodwill amount (in $ millions) recognised for the RTI acquisition."""
    return _fetch_goodwill_amount("RTI")


def calculate_absolute_difference(value_one: int, value_two: int) -> int:
    """Return the absolute difference between two integer values."""
    return abs(value_one - value_two)
