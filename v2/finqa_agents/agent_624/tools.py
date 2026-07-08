import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Helper to open connection (internal use only – NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _fetch_single_float(query: str, params: tuple) -> Optional[float]:
    """Utility to run a SELECT that is expected to return a single float cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# -----------------------------------------------------------------------------
# Exposed tools
# -----------------------------------------------------------------------------

def get_interest_rate_notional(year: int) -> float:
    """Return the notional amount (in millions) of the company’s interest-rate derivative contracts for the specified year."""
    value = _fetch_single_float(
        """
        SELECT notional_millions
        FROM derivative_notional
        WHERE year = ? AND contract_type = 'interest rate contracts'
        """,
        (year,),
    )
    if value is None:
        raise ValueError(f"No data for interest rate contracts in {year}")
    return value


def get_total_notional(year: int) -> float:
    """Return the aggregate notional amount (in millions) across all derivative contracts for the specified year."""
    value = _fetch_single_float(
        """
        SELECT notional_millions
        FROM derivative_notional
        WHERE year = ? AND contract_type = 'total'
        """,
        (year,),
    )
    if value is None:
        raise ValueError(f"No total notional data for {year}")
    return value


def list_available_contract_types(year: int):
    """Return a list of contract type names recorded for the specified year (excluding the aggregate 'total' row)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT contract_type
        FROM derivative_notional
        WHERE year = ? AND contract_type <> 'total'
        """,
        (year,),
    )
    types = [row[0] for row in cur.fetchall()]
    conn.close()
    return types


def calculate_percentage(part: float, whole: float) -> float:
    """Return percentage value (0-100) representing part / whole * 100 formatted to one decimal (still numeric)."""
    if whole == 0:
        raise ZeroDivisionError("Whole amount is zero, cannot compute percentage.")
    return round((part / whole) * 100, 1)
