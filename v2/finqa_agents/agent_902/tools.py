import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def _fetch_single_int(query: str, params: tuple) -> int:
    """Utility: execute a SELECT that returns a single integer cell."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH.resolve()} – did you run the DB generator?"
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No data returned from database for given parameters")
    return int(row[0])


def get_outstanding_shares(plan_category: str) -> int:
    """
    Return the number of shares of common stock to be issued upon exercise of
    outstanding options, warrants and rights for the provided plan category.

    Parameters
    ----------
    plan_category : str
        The exact text of the plan category (e.g.,
        "equity compensation plans approved by security holders").
    """
    query = """
        SELECT shares_to_be_issued
        FROM equity_compensation_plans
        WHERE plan_category = ?
    """
    return _fetch_single_int(query, (plan_category,))


def get_remaining_securities(plan_category: str) -> int:
    """
    Return the number of securities remaining available for future issuance
    under equity compensation plans for the provided plan category.

    Parameters
    ----------
    plan_category : str
        The exact text of the plan category.
    """
    query = """
        SELECT securities_remaining
        FROM equity_compensation_plans
        WHERE plan_category = ?
    """
    return _fetch_single_int(query, (plan_category,))


def add_numbers(first: int, second: int) -> int:
    """
    Add two integer values and return their sum. Useful for aggregating two
    metrics retrieved from other tools.
    """
    return int(first) + int(second)


__all__ = [
    "get_outstanding_shares",
    "get_remaining_securities",
    "add_numbers",
]