import sqlite3
from typing import List, Any

# Default path where the synthetic DB generator stores the SQLite file.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (kept internal – not exposed as tools in the docstrings)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Any:
    """Helper that executes *query* and returns the first column of the first row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s – params: %s" % (query, params))
        return row[0]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_available_restructuring_years() -> List[int]:
    """
    Return a list with every fiscal year for which the database contains
    restructuring & integration charges.  Useful as a discovery helper.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM restructuring_integration_charges ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def get_restructuring_integration_charge(year: int) -> float:
    """
    Fetch the amount (in million USD) of restructuring & integration charges
    associated with *year*.
    Example:  get_restructuring_integration_charge(2009)  →  63.2
    """
    return float(
        _fetch_one(
            "SELECT amount_million FROM restructuring_integration_charges WHERE year = ?;",
            (year,),
        )
    )


def get_diluted_eps(year: int) -> float:
    """
    Retrieve the diluted earnings-per-share (EPS) figure for the given *year*.
    The metric is stored in the financial_metrics table under the key
    "diluted_earnings_per_share".
    """
    return float(
        _fetch_one(
            "SELECT value FROM financial_metrics WHERE year = ? AND metric = 'diluted_earnings_per_share';",
            (year,),
        )
    )


def compute_square_ratio(numerator: float, denominator: float) -> float:
    """
    Compute the square of the ratio *numerator / denominator*.
    Returned value: (numerator / denominator) ** 2
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero.")
    return (numerator / denominator) ** 2


def multiply(a: float, b: float) -> float:
    """Simple multiplication helper returning *a × b*."""
    return a * b


def round_to_single_decimal(value: float) -> float:
    """Round *value* to a single decimal place (e.g. 23.07 → 23.1)."""
    return round(value, 1)
