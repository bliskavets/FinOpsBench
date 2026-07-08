import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default name used by generator

# ---------------------------------------------------------------------------
# Helper used internally by tools (not exposed as a tool itself)
# ---------------------------------------------------------------------------

def _query_amount(item: str, year: int) -> float:
    """Fetch the numeric amount (in millions) for *item* and *year* from the
    cash_balances table. This is an internal helper – the agent should interact
    through the exposed tools below rather than calling SQL directly."""
    if year not in (2009, 2010):
        raise ValueError("Only 2009 and 2010 data are available in the synthetic DB")

    column = "amount_2010" if year == 2010 else "amount_2009"

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        f"SELECT {column} FROM cash_balances WHERE lower(item)=?",
        (item.lower(),),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Item '{item}' not found in database")
    return float(row[0])

# ---------------------------------------------------------------------------
# Exposed agent tools
# ---------------------------------------------------------------------------

def get_amount_for_item_year(item: str, year: int = 2010) -> float:
    """
   Return the numerical amount (in millions) for a given balance-sheet item
    and year. Accepted years: 2009 or 2010.

    Example usage:
        >>> get_amount_for_item_year("cash performance bonds", 2010)
        3717.0
    """
    return _query_amount(item, year)


def sum_two_values(value1: float, value2: float) -> float:
    """
   Add two numeric values and return the sum. Use this to combine multiple
    retrieved amounts before further calculations.
    """
    return value1 + value2


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
   Calculate the percentage that *numerator* represents of *denominator* and
    return it as a string with a trailing percent sign. The *decimals*
    argument controls the number of digits after the decimal point.

    Example:
        >>> calculate_percentage(10, 40, decimals=1)
        '25.0%'
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage")
    pct = round(numerator / denominator * 100, decimals)
    # Format with the requested number of decimals
    format_str = "{:." + str(decimals) + "f}%"
    return format_str.format(pct)
