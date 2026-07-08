import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py

# -------------------------------------------------------------
# Helper (not a tool): cached database reader
# -------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_balance(year: int) -> float:
    """Low-level helper to retrieve year-end cash balance (in million USD).
    This function is *not* exposed to the agent – it just hides raw SQL access
    inside a cached helper that the public tools call.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT cash_balance_musd FROM financial_positions WHERE fiscal_year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No cash balance stored for fiscal year {year}.")
        return float(row[0])
    finally:
        conn.close()

# -------------------------------------------------------------
# Public tools that the agent can call
# -------------------------------------------------------------

def get_cash_balance_for_year(year: int) -> float:
    """Return the company’s cash, cash equivalents and marketable securities
    balance (in millions of USD) at fiscal year-end for the specified year.
    Example: get_cash_balance_for_year(2006) -> 761.8
    """
    return _get_balance(year)


def calculate_percent_change(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute the percent change from old_value to new_value and format it.
    The result is rounded to the requested number of decimals and returned
    as a string with a trailing percent sign (e.g., "86.9%").
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percent change.")
    pct = (new_value - old_value) / old_value * 100.0
    fmt = f"{{pct:.{decimals}f}}%"
    return fmt.format(pct=round(pct, decimals))

# A registry of the public callable tools – can be used by agent wrappers.
TOOLS = {
    "get_cash_balance_for_year": get_cash_balance_for_year,
    "calculate_percent_change": calculate_percent_change,
}
