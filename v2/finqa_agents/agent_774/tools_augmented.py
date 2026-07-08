import os
import sqlite3
from typing import List, Dict, Tuple

"""
A richer toolkit that sits on top of the *augmented* synthetic_finance.db created
by `synthetic_db_generator_augmented.py`.

Goals of the design
-------------------
1. Keep the **essential** abstractions needed to compute the 2007 net change in
   unrecognised tax benefits.
2. Sprinkle in *additional* tools whose data are irrelevant to the target
   question so that an agent must figure out which ones actually matter.
3. Ensure that the truthful path to the answer still requires *multiple* tool
   invocations (at least two: beginning‐of‐year & end‐of‐year balances – or the
   movements aggregation).

Monetary amounts are expressed in *thousands* of dollars unless otherwise
stated in the docstring of a function.
"""

DB_FILENAME = "synthetic_finance.db"

###############################################################################
# Low-level helpers (not exposed)                                             #
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    """Execute *query* expecting exactly one row to be returned."""
    if not os.path.exists(DB_FILENAME):
        raise FileNotFoundError(
            f"Database '{DB_FILENAME}' not found. Did you run the generator?"
        )
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Query returned no rows: " + query)
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    if not os.path.exists(DB_FILENAME):
        raise FileNotFoundError(
            f"Database '{DB_FILENAME}' not found. Did you run the generator?"
        )
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Core tools that are actually useful                                         #
###############################################################################

def get_ending_unrecognized_tax_benefit_balance(fiscal_year: int) -> int:
    """Return the *year-end* balance of unrecognised tax benefits for *fiscal_year*.

    Example: get_ending_unrecognized_tax_benefit_balance(2007) → 20409
    """
    row = _fetch_one(
        "SELECT balance FROM tax_benefit_balances WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    return row[0]


def get_beginning_unrecognized_tax_benefit_balance(fiscal_year: int) -> int:
    """Return the *beginning* balance for *fiscal_year*.

    Internally, this is just the year-end balance of the preceding fiscal year.
    Example: beginning balance for 2007 is the ending balance of 2006.
    """
    previous_year = fiscal_year - 1
    return get_ending_unrecognized_tax_benefit_balance(previous_year)


def get_unrecognized_tax_benefit_movements(fiscal_year: int) -> List[Dict[str, int]]:
    """Return all movement line-items that affected the balance during *fiscal_year*.

    Each dictionary contains:
      • description : str
      • amount      : int  (signed, thousands of dollars)
    """
    rows = _fetch_all(
        "SELECT description, amount FROM tax_benefit_movements WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    return [{"description": r[0], "amount": r[1]} for r in rows]


def get_total_unrecognized_tax_benefit_movements(fiscal_year: int) -> int:
    """Return the *net* sum of the movement amounts for *fiscal_year* (thousands)."""
    row = _fetch_one(
        "SELECT COALESCE(SUM(amount), 0) FROM tax_benefit_movements WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    return row[0]

###############################################################################
# Decoy / distraction tools                                                   #
###############################################################################

def list_fiscal_years_with_balance_data() -> List[int]:
    """Return all fiscal years for which any year-end balance is stored."""
    rows = _fetch_all("SELECT DISTINCT fiscal_year FROM tax_benefit_balances ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_stock_repurchases_summary(year: int) -> Dict[str, float]:
    """Return the total shares repurchased and total cost (millions) for *year*.

    This information stems from an **unrelated** disclosure – it is intentionally
    included to test whether an agent can ignore non-pertinent data.
    """
    row = _fetch_one(
        "SELECT COALESCE(SUM(shares), 0), COALESCE(SUM(cost), 0.0) FROM stock_repurchases WHERE substr(repurchase_date,1,4) = ?;",
        (str(year),),
    )
    return {"shares": row[0], "cost_millions": row[1]}

###############################################################################
# Symbol export                                                               #
###############################################################################

__all__ = [
    # useful tools
    "get_ending_unrecognized_tax_benefit_balance",
    "get_beginning_unrecognized_tax_benefit_balance",
    "get_unrecognized_tax_benefit_movements",
    "get_total_unrecognized_tax_benefit_movements",
    # decoys
    "list_fiscal_years_with_balance_data",
    "get_stock_repurchases_summary",
]
