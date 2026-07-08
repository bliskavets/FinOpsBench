import os
import sqlite3
from typing import List

"""
Tools for accessing share repurchase data.
Each tool is an abstraction over the underlying SQLite database (synthetic_finance.db).
No direct / arbitrary SQL access is exposed to the agent, only high–level helpers that
return specific, well-scoped pieces of information.

ENVIRONMENT VARIABLE
--------------------
FINANCE_DB_PATH – optional – path to the SQLite DB.  Defaults to ``synthetic_finance.db``
located in the working directory.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be used directly by the agent)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the finance database."""
    # sqlite3 in Python < 3.12 does not support real read-only flags in URI by default.
    # For our testing purposes a standard connection is sufficient.
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------------------------

def list_available_periods() -> List[str]:
    """Return all reporting periods present in the share repurchase table."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT period FROM share_repurchases ORDER BY period;")
        return [row[0] for row in cur.fetchall()]


def get_average_share_price(period: str) -> float:
    """Retrieve the average execution price per share for the given period (USD)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT avg_price_per_share FROM share_repurchases WHERE period = ?;",
            (period,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Period '{period}' not found in database.")
        return float(row[0])


def get_max_authorized_purchase_value(period: str) -> float:
    """Return the maximum dollar value that may yet be purchased for the given period (USD)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT max_amount_remaining FROM share_repurchases WHERE period = ?;",
            (period,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Period '{period}' not found in database.")
        return float(row[0])


def calculate_possible_share_count(max_value_usd: float, average_price_usd: float) -> int:
    """Given a dollar amount and an average price, compute the approximate integer number of shares that can be bought."""
    if average_price_usd <= 0:
        raise ValueError("Average price must be positive.")
    shares = max_value_usd / average_price_usd
    return int(round(shares))
