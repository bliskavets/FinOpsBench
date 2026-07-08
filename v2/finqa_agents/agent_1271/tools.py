import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################
# Helper – internal use only
############################

def _fetchone(query: str, params: tuple):
    """Utility wrapper around SQLite queries that returns a single value or None."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

####################################
# Public tools exposed to the agent
####################################

def list_available_credit_instruments() -> List[str]:
    """Return a list of all credit-related instrument names stored in the system.

    Useful for exploration when the agent does not know the exact wording of a row.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT name FROM credit_instruments ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def get_amount_for_instrument_and_year(instrument_name: str, year: int) -> Optional[float]:
    """Retrieve the gross contractual amount (in millions) for a given instrument and year.

    Parameters
    ----------
    instrument_name : str
        The full name of the credit instrument (case-insensitive match).
    year : int
        Calendar year for which the amount is requested (e.g., 2009).

    Returns
    -------
    float or None
        The amount in millions if found, otherwise None.
    """
    # Resolve instrument id first (case-insensitive)
    instr_id = _fetchone(
        "SELECT id FROM credit_instruments WHERE lower(name) = lower(?)", (instrument_name,)
    )
    if instr_id is None:
        return None

    return _fetchone(
        "SELECT amount FROM instrument_amounts WHERE instrument_id = ? AND year = ?",
        (instr_id, year),
    )


def compute_percentage_change(old_amount: float, new_amount: float, decimals: int = 1) -> str:
    """Compute percentage change between two numeric values.

    The result is rounded to the specified number of decimals and returned as a string
    with a '%' suffix; a minus sign indicates a decrease.
    """
    if old_amount == 0:
        raise ValueError("Old amount cannot be zero when computing percentage change.")
    pct = (new_amount - old_amount) / old_amount * 100.0
    pct = round(pct, decimals)
    # Format with sign only when positive to avoid '+': e.g., 3.2% or -1.0%
    return f"{pct:.{decimals}f}%"