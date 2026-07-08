import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool for the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a SELECT that is expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------

def get_foreign_currency_net_assets_fair_value(year: int) -> float:
    """
    Retrieve the fair value (in millions of USD) of net assets denominated in foreign
    currencies for the specified year.

    Args:
        year: Calendar year of interest (e.g. 2008).

    Returns:
        Fair value expressed in millions of USD.
    """
    query = """
        SELECT fair_value_millions
        FROM foreign_currency_net_assets
        WHERE year = ?
    """
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError(f"No fair value data found for year {year}.")
    return float(value)


def get_foreign_currency_net_assets_percentage_of_total(year: int) -> float:
    """
    Retrieve the percentage that foreign-currency-denominated net assets represent
    of total net assets for the specified year.

    Args:
        year: Calendar year of interest (e.g. 2008).

    Returns:
        Percentage of total net assets (e.g. 7.8 for 7.8%).
    """
    query = """
        SELECT percentage_of_total
        FROM foreign_currency_net_assets
        WHERE year = ?
    """
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError(f"No percentage-of-total data found for year {year}.")
    return float(value)


__all__ = [
    "get_foreign_currency_net_assets_fair_value",
    "get_foreign_currency_net_assets_percentage_of_total",
]