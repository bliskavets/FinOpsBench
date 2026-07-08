import sqlite3
import os
from typing import Dict, List, Tuple

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

#######################################################################
# Low-level helper (not exposed to the agent)                         #
#######################################################################

def _execute_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper that runs a read-only query against the sqlite DB."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

#######################################################################
# Public tools                                                        #
#######################################################################

def fetch_asset_amount(asset_type: str, fiscal_year: int) -> float:
    """
    Retrieve the reported amount (in billions of dollars) for a given asset
    type and fiscal year.

    Example usage:
        >>> fetch_asset_amount("cash", 2008)
        0.3
    """
    rows = _execute_query(
        """
        SELECT amount
          FROM consolidated_assets
         WHERE asset_type = ?
           AND fiscal_year = ?
        """,
        (asset_type, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No data found for asset_type='{asset_type}' and fiscal_year={fiscal_year}"
        )
    # primary key guarantees single row
    return rows[0][0]


def difference_in_amounts(amount_later: float, amount_earlier: float) -> float:
    """
    Compute the change between two amounts.

    The result is (amount_later − amount_earlier). A negative value signals a
    decrease; positive signals an increase.
    """
    return round(amount_later - amount_earlier, 10)  # extra precision if needed


def format_as_decimal_string(value: float) -> str:
    """
    Format a float so that it mirrors the financial footnote style used in the
    report, i.e. omit the leading zero before the decimal point.

    Examples:
        0.2  -> '.2'
        -0.1 -> '-.1'
        5.0  -> '5.0'
    """
    # keep one decimal place as in the original table
    txt = f"{value:.1f}"
    if txt.startswith("-0."):
        txt = txt.replace("-0.", "-.")
    elif txt.startswith("0."):
        txt = txt.replace("0.", ".")
    return txt
