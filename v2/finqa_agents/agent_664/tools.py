import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple):
    """Utility: run a scalar SQL query and return the first column of the first row."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows: %s" % query)
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_years_with_option_data(start_year: int, end_year: int) -> List[int]:
    """Return a list of distinct fiscal years (ascending) for which option-pricing
    assumptions are stored in the database between *start_year* and *end_year*
    inclusive.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM option_pricing_assumptions
            WHERE year BETWEEN ? AND ?
            ORDER BY year ASC;
            """,
            (start_year, end_year),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_expected_volatility_for_year(year: int) -> float:
    """Return the expected volatility (in percent, e.g. 41.7) used in the Black-Scholes
    valuation for the specified *year*.
    """
    return float(
        _fetch_single_value(
            "SELECT expected_volatility FROM option_pricing_assumptions WHERE year = ?;",
            (year,),
        )
    )


def average_numbers(numbers: List[float]) -> float:
    """Return the arithmetic mean of the supplied list of numbers. The caller must
    provide at least one number.
    """
    if not numbers:
        raise ValueError("Cannot average an empty list.")
    return sum(numbers) / len(numbers)
