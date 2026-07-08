import os
import sqlite3
from decimal import Decimal, ROUND_HALF_UP

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _fetch_amount(year: int, description: str) -> int:
    """Internal helper – fetches `amount` (in thousands) for a given year/description.
    Raises KeyError if no such record exists.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT amount
               FROM unrecognized_tax_benefits
              WHERE year = ? AND LOWER(description) = LOWER(?)""",
        (year, description),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise KeyError(f"No record for year={year}, description='{description}'.")
    return int(row[0])

# --------------------------- PUBLIC TOOLS ---------------------------------

def get_beginning_balance(year: int) -> int:
    """Return the beginning balance (in thousands of dollars) of unrecognized tax
    benefits for the specified fiscal year.
    Example: get_beginning_balance(2011) -> 156925
    """
    return _fetch_amount(year, "beginning balance")


def get_ending_balance(year: int) -> int:
    """Return the ending balance (in thousands of dollars) of unrecognized tax
    benefits for the specified fiscal year.
    Example: get_ending_balance(2011) -> 163607
    """
    return _fetch_amount(year, "ending balance")


def compute_percentage_change(original_amount: int, new_amount: int, decimals: int = 1) -> str:
    """Compute the percentage change from `original_amount` to `new_amount` and
    return it as a string formatted with the requested number of decimal places
    and a trailing percent sign.

    The calculation is:
        ((new - original) / original) * 100

    Rounding is HALF_UP to mimic common financial practice.
    Example: compute_percentage_change(100, 110) -> "10.0%"
    """
    if original_amount == 0:
        raise ZeroDivisionError("Original amount is zero – percentage change undefined.")

    pct = (Decimal(new_amount) - Decimal(original_amount)) / Decimal(original_amount) * Decimal(100)
    quant = "0." + "0" * (decimals - 1) + "1" if decimals > 0 else "1"
    pct_rounded = pct.quantize(Decimal(quant), rounding=ROUND_HALF_UP)
    return f"{pct_rounded}%"