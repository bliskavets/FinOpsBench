import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper ----------------------------------------------------------------------
# -----------------------------------------------------------------------------

def _query_db(query: str, params: tuple):
    """Utility helper to execute a single SELECT query and fetch one row."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {DB_PATH.absolute()}. Did you run the "
            "synthetic_db_generator.py script first?"
        )

    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        year = params[0] if params else "<unknown>"
        raise ValueError(f"No data found in the database for year {year}.")

    return row[0]


# -----------------------------------------------------------------------------
# Public tools (these will be exposed to the agent) ---------------------------
# -----------------------------------------------------------------------------

def get_weighted_average_coupon(year: int) -> float:
    """Return the weighted-average coupon (as a percentage, e.g. 4.4) for long-term borrowings at period-end for the given year."""
    query = "SELECT weighted_avg_coupon FROM long_term_borrowings WHERE year = ?;"
    return _query_db(query, (year,))


def get_effective_average_borrowing_rate_after_swaps(year: int) -> float:
    """Return the effective average borrowing rate after swaps (as a percentage, e.g. 2.3) for long-term borrowings at period-end for the given year."""
    query = "SELECT effective_avg_after_swaps FROM long_term_borrowings WHERE year = ?;"
    return _query_db(query, (year,))


def compute_difference(higher_rate: float, lower_rate: float) -> float:
    """Return the rounded (to one decimal) difference between two rates supplied as percentages.

    Example:
        >>> compute_difference(4.4, 2.3)
        2.1
    """
    return round(higher_rate - lower_rate, 1)  # positive difference expected
