import sqlite3
from pathlib import Path
from typing import Optional

"""
Tool layer for the Loews-Hotels synthetic environment (basic version).
Each public function represents a tool that an agent can call.  Direct SQL
queries are NOT exposed; instead, the agent must rely on these abstractions
and combine the results through reasoning to reach the final answer.

Current database schema (from synthetic_db_generator.py):
    Table: hotels
        name            TEXT PRIMARY KEY
        location        TEXT
        contract_type   TEXT
        expiry_year     INTEGER   -- can be NULL
        renewal_years   INTEGER   -- can be NULL (interpreted as 0)
"""

DB_FILE = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_db_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    db_path = Path(DB_FILE)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Expected database file '{DB_FILE}' not found. Make sure the synthetic "
            "database has been generated before using the tools."
        )
    # Using URI mode to open as read-only avoids accidental modifications.
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    return conn


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Helper for executing a query that returns a single (possibly NULL) value."""
    with _get_db_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        return None
    return row[0]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_contract_expiry_year(hotel_name: str) -> Optional[int]:
    """Return the stated expiry year of the contract for the given hotel.

    If the database entry has NULL for expiry_year, the tool returns None.
    Example:
        >>> get_contract_expiry_year("Loews Santa Monica Beach Hotel")
        2018
    """
    query = "SELECT expiry_year FROM hotels WHERE LOWER(name) = LOWER(?)"
    return _fetch_single_value(query, (hotel_name,))


def get_renewal_option_years(hotel_name: str) -> int:
    """Return the number of years in the optional renewal term for the hotel.

    If no renewal option exists (NULL or 0 in the DB), the function returns 0.
    Example:
        >>> get_renewal_option_years("Loews Santa Monica Beach Hotel")
        5
    """
    query = "SELECT COALESCE(renewal_years, 0) FROM hotels WHERE LOWER(name) = LOWER(?)"
    result = _fetch_single_value(query, (hotel_name,))
    return result if result is not None else 0


def add_years(start_year: int, years_to_add: int) -> int:
    """Utility tool that adds a number of years to a given start year.

    This simple arithmetic tool intentionally exists so that an agent can
    rely on tool-calls (instead of internal arithmetic) to produce the final
    contract end year.
    Example:
        >>> add_years(2018, 5)
        2023
    """
    return int(start_year) + int(years_to_add)


# A registry of all public tool functions can help external agent loaders.
PUBLIC_TOOLS = {
    "get_contract_expiry_year": get_contract_expiry_year,
    "get_renewal_option_years": get_renewal_option_years,
    "add_years": add_years,
}

__all__ = [*PUBLIC_TOOLS.keys()]