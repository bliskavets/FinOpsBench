import os
import sqlite3
from typing import Optional

# Path to the SQLite database that synthetic_db_generator.py creates.
# We assume the DB file lives in the same directory as this tools.py file,
# with the default name `synthetic_finance.db`.
_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(path: str = _DB_PATH):
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # Opening read-only ensures agents cannot mutate the DB accidentally.
    uri_path = f"file:{os.path.abspath(path)}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


def _fetch_one(query: str, params: tuple) -> Optional[sqlite3.Row]:
    with _get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def fetch_fair_value_by_date(valuation_date: str) -> float:
    """
    Return the total fair value (in millions of USD) of the performance share
    unit valuation performed on the given valuation_date (ISO format, e.g.
    "2011-07-01").

    Example usage:
        total = fetch_fair_value_by_date("2011-07-01")
    """
    row = _fetch_one(
        "SELECT fair_value_millions FROM valuation WHERE valuation_date = ?;",
        (valuation_date,),
    )
    if row is None:
        raise ValueError(f"No valuation found for date {valuation_date}")
    return float(row["fair_value_millions"])


def fetch_allocated_amount_by_date_and_description(valuation_date: str, allocation_description: str) -> float:
    """
    Return the allocation amount (in millions of USD) that matches the given
    description for the valuation performed on valuation_date.

    Example usage:
        post_merger = fetch_allocated_amount_by_date_and_description(
            "2011-07-01", "Post-merger services"
        )
    """
    row = _fetch_one(
        """
        SELECT va.amount_millions
        FROM valuation_allocations AS va
        JOIN valuation AS v ON v.id = va.valuation_id
        WHERE v.valuation_date = ? AND va.allocation_description = ?;
        """,
        (valuation_date, allocation_description),
    )
    if row is None:
        raise ValueError(
            f"No allocation '{allocation_description}' found for date {valuation_date}"
        )
    return float(row["amount_millions"])


def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """
    Calculate `part / whole * 100` as a percentage string rounded to `precision`
    decimal places. Returns a string such as "84.9%".

    Example:
        pct = calculate_percentage(7.3, 8.6)
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero to compute a percentage.")
    pct = round((part / whole) * 100, precision)
    # Format with the requested number of decimals.
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

# A collection of all public tools that an external agent can access.
__all__ = [
    "fetch_fair_value_by_date",
    "fetch_allocated_amount_by_date_and_description",
    "calculate_percentage",
]
