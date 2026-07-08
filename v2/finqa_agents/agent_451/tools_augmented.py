import sqlite3
from typing import Optional, Tuple

"""
Augmented toolset that sits on top of the more elaborate SQLite schema
produced by **synthetic_db_generator_augmented.py**.  The target question is

    "By how much did asset-retirement obligations increase from 2006 to 2007?"

Solving this requires at least three conceptual hops:
  1. Resolve which fiscal year immediately precedes 2007 (→ 2006) by means of
     an explicit lookup in the `years` table.
  2. Pull the *ending* Asset-Retirement-Obligation (ARO) balances for both
     2007 and the previously resolved baseline year.
  3. Perform arithmetic (difference ➜ percentage conversion) and output a
     nicely-formatted percentage string.

The public API below purposefully exposes granular tools so that an agent has
multiple ways to compose the final answer.  A handful of distractor helpers
around *liabilities incurred* are added as red herrings.
"""

###############################################################################
# Constants & internal helpers                                                #
###############################################################################

# Location of the SQLite file.  Must be identical to the path used by the DB
# generator and by the evaluation harness.
DB_PATH: str = "synthetic_finance.db"


def _query_single_value(query: str, params: Tuple) -> Optional[float]:
    """Low-level helper that returns the first column of the first row—or None.

    The database is opened read-only via URI mode so that tool users cannot
    mutate the underlying data inadvertently.
    """
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

###############################################################################
# Core tools (needed for the correct plan)                                   #
###############################################################################

def fetch_previous_year(year: int) -> int:
    """Return the *previous* fiscal year according to the `years` mapping table."""
    prev = _query_single_value(
        "SELECT prev_year FROM years WHERE year = ?;", (year,)
    )
    if prev is None:
        raise ValueError(f"No mapping found for year {year} in `years` table.")
    return int(prev)


def fetch_aro_ending_balance(year: int) -> float:
    """Retrieve the Asset-Retirement-Obligation ending balance (millions USD)."""
    bal = _query_single_value(
        "SELECT balance_mil FROM aro_ending_balances WHERE year = ?;", (year,)
    )
    if bal is None:
        raise ValueError(f"No ARO ending balance found for fiscal year {year}.")
    return float(bal)


def compute_difference(new_value: float, old_value: float) -> float:
    """Return *new_value − old_value* (can be negative)."""
    return new_value - old_value


def compute_percent_of_base(delta: float, base: float) -> float:
    """Convert an absolute change to a percentage of *base* (Δ ÷ base × 100)."""
    if base == 0:
        raise ZeroDivisionError("Cannot compute percentage with base = 0.")
    return (delta / base) * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Return the percentage rounded to *decimals* places plus a percent sign."""
    return f"{round(value, decimals)}%"

###############################################################################
# Decoy / distraction tools (not required but available to the agent)        #
###############################################################################

def fetch_liabilities_incurred(year: int) -> float:
    """Decoy: Get the liabilities-incurred figure for the given year (millions)."""
    amt = _query_single_value(
        "SELECT amount_mil FROM liabilities_incurred WHERE year = ?;", (year,)
    )
    if amt is None:
        raise ValueError(f"No liabilities-incurred data for year {year}.")
    return float(amt)


def compute_liabilities_growth(year: int) -> float:
    """Decoy: Compute percentage growth of ‘liabilities incurred’ vs prev year."""
    prev = fetch_previous_year(year)
    cur_val = fetch_liabilities_incurred(year)
    prev_val = fetch_liabilities_incurred(prev)
    return compute_percent_of_base(cur_val - prev_val, prev_val)
