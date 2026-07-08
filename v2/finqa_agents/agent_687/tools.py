"""
Tools for querying synthetic finance database and performing basic calculations.
These abstractions intentionally hide the underlying SQL so that an agent must
combine several tool invocations to reach the final answer.

Every tool is a **pure function** – it does not maintain state between calls.
Each function returns a Python primitive (int, float, str, list, etc.) so that
agents can read and manipulate the outputs with ordinary reasoning steps.
"""

import sqlite3
from pathlib import Path
from typing import List

# Default location of the database produced by synthetic_db_generator.py
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _query_single_int(query: str, params: tuple) -> int:
    """Internal helper to fetch a single integer result from the database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No data returned from database for given query/parameters.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def get_natural_gas_marketed(year: int) -> int:
    """
    Return the amount of natural gas marketed (in Bcf) for the specified year.

    Parameters
    ----------
    year : int
        Calendar year for which the marketed volume is requested (e.g., 2010).

    Returns
    -------
    int
        Natural gas marketed in billion cubic feet (Bcf) for the requested year.
    """
    query = (
        "SELECT natural_gas_marketed_bcf FROM operating_information WHERE year = ?"
    )
    return _query_single_int(query, (year,))


def calculate_percentage_change(original_value: int, new_value: int) -> str:
    """
    Calculate the percentage change from `original_value` to `new_value`.

    The percentage is rounded to the nearest whole percent and expressed with a
    sign and a percent symbol. For example, if the change is -7.6%, the function
    returns "-8%";
    if the change is +12.3%, it returns "+12%" (or "12%", retaining sign).

    Parameters
    ----------
    original_value : int
        The baseline value (denominator of the percent-change formula).
    new_value : int
        The value to compare against the baseline.

    Returns
    -------
    str
        A string containing the percent change, rounded to the nearest integer
        and followed by "%".
    """
    if original_value == 0:
        raise ValueError("Original value cannot be zero when computing percentage change.")

    pct = (new_value - original_value) / original_value * 100.0
    pct_rounded = int(round(pct))
    # Include sign for positive numbers to make the direction explicit
    if pct_rounded > 0:
        return f"+{pct_rounded}%"
    else:
        return f"{pct_rounded}%"


# A convenience list of exportable tools for easy registration with an agent
__all__: List[str] = [
    "get_natural_gas_marketed",
    "calculate_percentage_change",
]
