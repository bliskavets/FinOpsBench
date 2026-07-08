import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # All tools will read from this SQLite file

###############################################################################
# Basic helpers (NOT exposed to the agent – therefore no docstring)
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper for running a SELECT that must return exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("Query returned no rows – params were %s" % (params,))
    return row[0]

###############################################################################
# TOOLS AVAILABLE TO THE AGENT
###############################################################################

def get_opening_balance_thousands(fiscal_year: int) -> int:
    """
   Return the opening gross unrecognized tax benefit balance (in thousands of
    USD) for the given fiscal year.

    Example: get_opening_balance_thousands(2011)  -> 19900
    """
    query = (
        "SELECT amount_thousands FROM unrecognized_tax_benefits "
        "WHERE category = 'opening_balance' AND period_label LIKE ?"
    )
    like_param = f"FY{fiscal_year} %"
    return _fetch_single_value(query, (like_param,))

def get_closing_balance_thousands(fiscal_year: int) -> int:
    """
   Return the closing gross unrecognized tax benefit balance (in thousands of
    USD) for the given fiscal year.

    Example: get_closing_balance_thousands(2011) -> 32136
    """
    query = (
        "SELECT amount_thousands FROM unrecognized_tax_benefits "
        "WHERE category = 'closing_balance' AND period_label LIKE ?"
    )
    like_param = f"FY{fiscal_year} %"
    return _fetch_single_value(query, (like_param,))

def calculate_percentage_change(start_amount: Union[int, float], end_amount: Union[int, float]) -> float:
    """
   Compute the percentage change from `start_amount` to `end_amount`.
    The result is returned as a floating-point value rounded to one decimal
    place.  Positive values denote an increase; negative denote a decrease.

    Example: calculate_percentage_change(100, 110) -> 10.0
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing percentage change")
    pct = (end_amount - start_amount) / start_amount * 100
    return round(pct, 1)
