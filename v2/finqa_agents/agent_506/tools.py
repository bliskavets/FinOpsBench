import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# -------------------- internal helpers --------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility that opens a read-only connection, executes the query and
    returns the first column of the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])
    finally:
        conn.close()

# ------------------------- TOOLS --------------------------

def get_impact_amount_for_year(year: int) -> float:
    """
    Retrieve the dollar amount (in millions) of unrecognized tax benefits
    that would impact the effective tax rate if they were recognised for
    the specified fiscal year.
    Example:
        >>> get_impact_amount_for_year(2010)
        85.0
    """
    value = _fetch_single_value(
        "SELECT impact_million FROM impact_effective_tax_rate WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No impact data available for year {year}.")
    return value


def get_unrecognized_tax_benefits_balance(year: int) -> float:
    """
    Return the closing balance (in millions) of unrecognized tax benefits
    at December 31st of the given year.
    Example:
        >>> get_unrecognized_tax_benefits_balance(2010)
        100.0
    """
    value = _fetch_single_value(
        "SELECT balance_million FROM unrecognized_tax_benefits_balance WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No balance data available for year {year}.")
    return value
