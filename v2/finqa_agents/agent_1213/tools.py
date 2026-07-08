import os
import sqlite3
from typing import List

# This file defines the ONLY interface an agent will be able to call in order to
# access information about the scenario.  The agent is NOT allowed to issue raw
# SQL – every interaction must go through one of the following helper
# functions that wrap the underlying SQLite database.

# Path to the pre-generated synthetic database (created by synthetic_db_generator.py)
DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

######################################################################
# Utility helpers (not exposed as public tools)                      #
######################################################################

def _fetch_single_value(query: str, params: tuple = ()):  # type: ignore[override]
    """Internal helper that executes *one* SELECT returning a single scalar."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from database for given parameters.")
    return row[0]

######################################################################
# -------------------------  PUBLIC TOOLS  ------------------------- #
######################################################################

def list_all_transactions() -> List[str]:
    """Return the names of all recorded acquisition transactions.

    Typical first step: an agent may call this to discover the exact
    transaction naming used inside the database before querying for
    numeric details.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT transaction_name FROM acquisitions ORDER BY id;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_cash_consideration(transaction_name: str) -> int:
    """Return the cash consideration (in thousands of USD) for a given transaction."""
    return int(
        _fetch_single_value(
            "SELECT cash_consideration FROM acquisitions WHERE transaction_name = ?;",
            (transaction_name,),
        )
    )


def get_total_consideration(transaction_name: str) -> int:
    """Return the total consideration (in thousands of USD) for a given transaction."""
    return int(
        _fetch_single_value(
            "SELECT total_consideration FROM acquisitions WHERE transaction_name = ?;",
            (transaction_name,),
        )
    )


def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Utility tool that returns `numerator / denominator` as a percentage string.

    Example, if numerator = 15750, denominator = 21750 and decimals = 1,
    the function returns "72.4%" (matching normal rounding rules).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = numerator / denominator * 100
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(pct)
