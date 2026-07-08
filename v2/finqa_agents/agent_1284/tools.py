import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Low-level helpers (kept private – NOT exposed as tools in the __all__ list)
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Optional[tuple] = None) -> int:
    """Internal helper to fetch a single integer value from the database."""
    params = params or ()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Expected a single row, got nothing for: " + query)
        return row[0]

# -----------------------------------------------------------------------------
# Exposed tools (these are the only functions the agent will be allowed to call)
# -----------------------------------------------------------------------------

def get_beginning_nonvested_outstanding(year: int) -> int:
    """
   Return the number of non-vested performance share units that were outstanding
    at **January 1** of the given fiscal year.
    """
    query = (
        "SELECT shares FROM performance_share_units "
        "WHERE description LIKE 'outstanding at january 1 %' "
        "  AND fiscal_year = ? LIMIT 1"
    )
    return _fetch_single_value(query, (year,))


def get_vesting_transfer_change(year: int) -> int:
    """
   Return the change in share count (a negative number) related to "vesting and
    transfer of ownership to recipients" during the specified fiscal year.
    """
    query = (
        "SELECT shares FROM performance_share_units "
        "WHERE description LIKE 'vesting and transfer%' "
        "  AND fiscal_year = ? LIMIT 1"
    )
    return _fetch_single_value(query, (year,))


def calculate_balance_without_grants(starting_shares: int, vested_change: int) -> int:
    """
   Given the beginning outstanding non-vested shares and the change due to
    vesting/transfer, compute what the year-end non-vested balance would be
    **assuming no new grants were made during the year**.
    """
    return starting_shares + vested_change


__all__ = [
    "get_beginning_nonvested_outstanding",
    "get_vesting_transfer_change",
    "calculate_balance_without_grants",
]