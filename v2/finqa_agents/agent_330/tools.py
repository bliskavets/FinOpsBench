"""tools.py

A minimal toolkit over the synthetic_finance.db database that allows an
agent to obtain effective tax-rate numbers and calculate their change.
The tools are intentionally kept granular so that the agent has to
perform more than one call to arrive at the final answer (multi-hop
reasoning).
"""

import os
import sqlite3
from typing import Union

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # The URI trick makes the database read-only (prevents accidental writes).
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#  Primary data-access tools
# ---------------------------------------------------------------------------

def fetch_effective_tax_rate(year: int) -> float:
    """Return the effective corporate tax rate (in percent) for the given year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g., 2003).

    Returns
    -------
    float
        Effective tax rate for that year, expressed as a plain percentage
        number (e.g., 36.6 for 36.6%).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT effective_tax_rate FROM tax_rates WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No effective tax-rate data found for year {year}.")
    return float(row[0])


# ---------------------------------------------------------------------------
#  Helper / calculation tools
# ---------------------------------------------------------------------------

def calculate_change(previous_rate: Union[int, float], current_rate: Union[int, float]) -> float:
    """Compute the signed change between two tax-rate figures.

    The result is *current_rate - previous_rate* so a negative value
    indicates a decrease, and a positive value an increase.
    """
    return float(current_rate) - float(previous_rate)


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage value with the requested precision.

    Examples
    --------
    >>> format_percentage(-5.5)
    '-5.5%'
    >>> format_percentage(3.21, decimals=2)
    '3.21%'
    """
    formatted = f"{value:.{decimals}f}%"
    # Remove a leading '+', if any; we leave the minus sign intact.
    if formatted.startswith("+"):
        formatted = formatted[1:]
    return formatted


# A small mapping that can help the agent discover available tools when it
# inspects the module programmatically (optional but handy).
__all__ = [
    "fetch_effective_tax_rate",
    "calculate_change",
    "format_percentage",
]