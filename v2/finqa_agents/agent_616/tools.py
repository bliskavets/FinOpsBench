import sqlite3
from typing import List, Tuple, Optional
from pathlib import Path

# Default location of the sqlite database that `synthetic_db_generator.py` creates
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

#######################################################################
# LOW-LEVEL DB ACCESSOR (private – NOT exposed as a tool)
#######################################################################

def _query_single_value(query: str, params: Tuple = (), db_path: Optional[Path] = None) -> float:
    """Helper that executes a SQL query expected to return a single numeric value."""
    db_path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    if result is None or result[0] is None:
        raise ValueError("No data returned from the database for query: %s" % query)
    value = float(result[0])
    conn.close()
    return value

#######################################################################
# TOOLS AVAILABLE TO THE AGENT
#######################################################################

def get_operating_lease_commitment_amount(year: str) -> float:
    """Return the future minimum commitment amount (in millions) for the given year under the company's operating leases.

    Example usage:
        >>> get_operating_lease_commitment_amount("2017")
        142.0
    """
    query = "SELECT amount FROM operating_lease_commitments WHERE year = ?"
    return _query_single_value(query, (year,))


def get_operating_lease_total_commitments() -> float:
    """Return the total future minimum commitments (in millions) for all years under the company's operating leases."""
    query = "SELECT amount FROM operating_lease_commitments WHERE LOWER(year) = 'total'"
    return _query_single_value(query)


# Expose tools for easy import elsewhere
__all__ = [
    "get_operating_lease_commitment_amount",
    "get_operating_lease_total_commitments",
]