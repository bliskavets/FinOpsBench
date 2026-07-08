import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# tools.py – Abstractions that an agent can call in order to retrieve the
#            information required to answer the question *without* allowing
#            arbitrary SQL access.
#
# NOTE: All tools open the SQLite database in read-only mode and close it right
#       afterwards so that they stay completely stateless between calls.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

# Helper --------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple):
    """Execute a SELECT that is expected to return exactly one row / one value."""
    if not _DB_PATH.exists():
        raise FileNotFoundError("Database file 'synthetic_finance.db' was not found. Did you run the generator script?")
    conn = sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No matching data found for parameters: %s" % (params,))
        return row[0]
    finally:
        conn.close()

# Tools ---------------------------------------------------------------------

def get_available_regions(year: int) -> List[str]:
    """
    Return a list of regions that have *proved undeveloped* reserve entries
    for the specified calendar `year`.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError("Database file 'synthetic_finance.db' was not found. Did you run the generator script?")
    conn = sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT region FROM reserves
            WHERE year = ? AND reserve_type = 'proved_undeveloped'
            ORDER BY region COLLATE NOCASE;
            """,
            (year,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_proved_undeveloped_reserves(year: int, region: str) -> int:
    """
    Retrieve the amount (in MMBOE) of *proved undeveloped* reserves for the
    provided `year` and geographic `region`.

    Example: get_proved_undeveloped_reserves(2013, "US") -> 258
    """
    return int(
        _fetch_one(
            """
            SELECT amount_mmboe FROM reserves
            WHERE year = ? AND region = ? AND reserve_type = 'proved_undeveloped';
            """,
            (year, region),
        )
    )


def calculate_percentage(numerator: int, denominator: int, decimals: int = 0) -> str:
    """
    Utility helper that takes a `numerator` and a `denominator` and returns the
    percentage as a string with an optional number of decimal places (default
    0) followed by the percent symbol.  The value is *rounded* using Python's
    built-in round() which implements bankers rounding.

    Example: calculate_percentage(1, 3) -> '33%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    factor = 100 * numerator / denominator
    formatted = round(factor, decimals) if decimals > 0 else round(factor)
    if decimals == 0:
        formatted = int(formatted)  # strip trailing .0 for ints
    return f"{formatted}%"