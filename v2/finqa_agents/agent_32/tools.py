import os
import sqlite3
from typing import Optional

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# -----------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool – kept private on purpose)
# -----------------------------------------------------------------------------

def _query_single_fee(year: int, fee_type: str) -> Optional[float]:
    """Internal helper that returns one fee value (in millions) for the given
    year & fee_type or None if it does not exist. It never raises on missing
    rows, it just returns None.  The helper is *not* exposed in the __all__ so
    that an agent cannot call it directly – they need to rely on the
    abstractions below.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM fees WHERE year = ? AND fee_type = ? LIMIT 1;",
        (year, fee_type),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return float(row[0])
    return None

# -----------------------------------------------------------------------------
# Public tool functions available to the agent
# -----------------------------------------------------------------------------

def get_available_fee_categories() -> list:
    """Return a list of all unique fee categories that exist in the data base.
    Example return: ["management", "leasing", "construction_and_development"].
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT fee_type FROM fees ORDER BY fee_type ASC;")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def get_management_fee(year: int) -> Optional[float]:
    """Return the management fee (in millions) for the given year if present.
    Example usage: get_management_fee(2016) -> 4.5
    """
    return _query_single_fee(year, "management")


def get_leasing_fee(year: int) -> Optional[float]:
    """Return the leasing fee (in millions) for the given year if present.
    Example usage: get_leasing_fee(2016) -> 2.4
    """
    return _query_single_fee(year, "leasing")


def get_construction_development_fee(year: int) -> Optional[float]:
    """Return the construction and development fee (in millions) for the given
    year if present.
    Example usage: get_construction_development_fee(2016) -> 8.0
    """
    return _query_single_fee(year, "construction_and_development")


# Provide an explicit list so that an agent interface (like smol-agents) can
# easily introspect which functions are exportable as tools.
__all__ = [
    "get_available_fee_categories",
    "get_management_fee",
    "get_leasing_fee",
    "get_construction_development_fee",
]