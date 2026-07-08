import os
import sqlite3
from typing import Optional

"""
Tools (Step 3)
==============
A small toolbox that exposes high-level, human–readable helper functions which
retrieve data from the synthetic_finance.db database and perform simple
post-processing.  These tools are the *only* interface an agent will have to
the underlying data – direct SQL access is not permitted.

The toolbox is purposely split into several tiny utilities so that answering

    "What portion of the IPO net proceeds was used for redemptions of class B
     and class C (series I) common stock on March 2008?"

requires a *multi-hop* reasoning chain:

1. Call `get_net_ipo_proceeds_billion()` to obtain the total IPO proceeds.
2. Call `get_march_2008_redemption_b_c_series_i_billion()` to obtain the cash
   outflow for the relevant redemption.
3. Call `calculate_percentage(part, whole)` to transform the two raw numbers
   into a percentage value.

Extra utility `get_october_2008_redemption_c_series_ii_iii_billion()` is also
exposed.  It is **not** needed for the correct answer but acts as a potential
red-herring, increasing the environment’s complexity.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _db_path() -> str:
    """Return absolute path to the synthetic_finance.db file located in the
    same directory tree as this tools.py module."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "synthetic_finance.db")


def _fetch_amount(category: str) -> Optional[float]:
    """Internal utility: fetch the `amount_billion` from `transactions` table
    for the row whose *category* column matches the supplied string.

    Returns None if no such row exists.
    """
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_billion FROM transactions WHERE category = ? LIMIT 1",
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_net_ipo_proceeds_billion() -> float:
    """Return the total net IPO proceeds expressed in billions of USD."""
    amount = _fetch_amount("net_ipo_proceeds")
    if amount is None:
        raise RuntimeError("Net IPO proceeds figure not found in database.")
    # The stored figure is positive (+19.1).  We pass it straight through.
    return amount


def get_march_2008_redemption_b_c_series_i_billion() -> float:
    """Return the cash amount (in billions USD) used in March-2008 to redeem
    class B and class C (series I) common stock.

    The value is negative in the database because it represents a cash outflow.
    """
    amount = _fetch_amount("redemption_class_b_c_series_i")
    if amount is None:
        raise RuntimeError("Redemption figure for class B & C (series I) not found.")
    return amount


def get_october_2008_redemption_c_series_ii_iii_billion() -> float:
    """(Decoy tool) Return the October-2008 redemption amount for class C
    (series II & III) common stock.  Not required for the main question."""
    amount = _fetch_amount("redemption_c_series_ii_iii")
    if amount is None:
        raise RuntimeError("October 2008 redemption figure not found.")
    return amount


def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Compute `abs(part) / whole` expressed as a percentage string.

    Example:
        >>> calculate_percentage(-13.4, 19.1)
        '70.2%'
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero when calculating a percentage.")
    portion = abs(part) / abs(whole) * 100.0
    rounded = round(portion, precision)
    return f"{rounded}%"