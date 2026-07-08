import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default path; tests will ensure the file exists before import

# ---------------------------------------------------------------------------
# Utility layer (NOT exposed as tools): internal helper to run a read-only query
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: tuple):
    """Internal helper that returns the first column of the first row for the query."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]

# ---------------------------------------------------------------------------
# TOOLS – functions the agent can call
# ---------------------------------------------------------------------------

def get_years_with_volatility_data() -> List[int]:
    """Return a list of fiscal years for which an “expected volatility” assumption exists."""
    query = (
        "SELECT DISTINCT year FROM black_scholes_assumptions "
        "WHERE parameter = 'expected volatility' ORDER BY year ASC;"
    )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_expected_volatility(year: int) -> float:
    """Return the expected volatility percentage for the given fiscal year."""
    value = _fetchone(
        "SELECT value FROM black_scholes_assumptions WHERE year = ? AND parameter = 'expected volatility';",
        (year,),
    )
    return float(value)


def calculate_range(numbers: List[float]) -> float:
    """Calculate the numerical range (max minus min) of the supplied list of floats."""
    if not numbers:
        raise ValueError("Empty list provided to calculate_range")
    return max(numbers) - min(numbers)
