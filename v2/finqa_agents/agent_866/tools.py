import sqlite3
from typing import Optional

DB_PATH = "./synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper that executes a SQL query expected to return a single row / single column.
    Returns None if no row was found.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def get_component_aum(component_name: str, year: int) -> Optional[int]:
    """Return the AUM (in millions) for the given component and year.
    Example use-case: Retrieve "asset allocation and balanced" AUM for 2014.
    """
    query = """
        SELECT value_millions
        FROM multi_asset_values
        WHERE component_name = ? AND year = ?
    """
    return _fetch_single_value(query, (component_name.lower(), year))


def get_total_multi_asset_aum(year: int) -> Optional[int]:
    """Return the total multi-asset AUM (in millions) for the specified year."""
    query = """
        SELECT value_millions
        FROM multi_asset_values
        WHERE component_name = 'multi-asset total' AND year = ?
    """
    return _fetch_single_value(query, (year,))


def calculate_percentage(part: int, whole: int, decimals: int = 2) -> str:
    """Compute `part` as a percentage of `whole` and return a string formatted
    with the requested number of decimal places followed by a percent sign.
    If either `part` or `whole` is None, returns an empty string.
    """
    if part is None or whole in (None, 0):
        return ""
    percentage = (part / whole) * 100
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(percentage)
