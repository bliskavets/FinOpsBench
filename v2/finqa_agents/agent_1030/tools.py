import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the synthetic finance database."""
    # Using uri to ensure read-only mode (prevents accidental writes by agents)
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Helper (NOT exposed as a tool) ------------------------------------------------
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Any:
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools -----------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_payment_years() -> List[int]:
    """Return a list of individual years (as integers) for which future minimum lease payments are scheduled.
    Excludes aggregated rows such as 'years thereafter', 'total', etc.
    Example return: [2018, 2019, 2020, 2021, 2022]
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT label FROM lease_minimum_payments
        WHERE label GLOB '[0-9][0-9][0-9][0-9]'
        ORDER BY CAST(label AS INTEGER)
        """
    )
    years = [int(row[0]) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return years


def get_amount_for_year(year: int) -> int:
    """Return the future minimum lease payment amount (in thousands) due in the given calendar year.
    Raises ValueError if the year is not present in the schedule.
    """
    amount = _fetchone(
        "SELECT amount_thousands FROM lease_minimum_payments WHERE label = ?", (str(year),)
    )
    if amount is None:
        raise ValueError(f"No payment information found for year {year}.")
    return int(amount)


def get_total_future_minimum_lease_payments() -> int:
    """Return the total future minimum lease payments amount (in thousands)."""
    amount = _fetchone(
        "SELECT amount_thousands FROM lease_minimum_payments WHERE label = 'total'"
    )
    if amount is None:
        raise RuntimeError("Total future minimum lease payments not found in database.")
    return int(amount)
