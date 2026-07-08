import sqlite3
import os
from typing import List, Optional

# -----------------------------------------------------------------------------
# Internal DB helper
# -----------------------------------------------------------------------------

DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _select_one(query: str, params: Optional[tuple] = None):
    """Run a SELECT returning a single row (first column) helper."""
    if params is None:
        params = ()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None


def _select_all(query: str, params: Optional[tuple] = None):
    """Run a SELECT returning multiple rows helper."""
    if params is None:
        params = ()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT
# -----------------------------------------------------------------------------


def list_espp_offering_ids_for_year(year: int) -> List[int]:
    """
    Return a list of ESPP *offering IDs* that belong to the specified calendar
    **year**.  Employees can buy shares in two distinct six-month periods each
    year, so more than one ID is expected.
    """
    rows = _select_all(
        "SELECT offering_id FROM esp_offering_periods WHERE year = ? ORDER BY offering_id;",
        (year,),
    )
    return [int(r[0]) for r in rows]


def get_shares_purchased_in_offering(offering_id: int) -> int:
    """
    For a given *offering_id*, return the number of shares employees actually
    purchased through the ESPP during that offering period.
    """
    shares = _select_one(
        "SELECT shares_purchased FROM esp_offering_summary WHERE offering_id = ?;",
        (offering_id,),
    )
    if shares is None:
        raise ValueError(f"No ESPP summary found for offering_id {offering_id}.")
    return int(shares)


def get_weighted_average_share_price_for_year(year: int) -> float:
    """
    Return the calendar-year weighted-average price (USD) that employees paid
    per share via the ESPP.
    """
    price = _select_one(
        "SELECT weighted_avg_price FROM esp_weighted_prices WHERE year = ?;",
        (year,),
    )
    if price is None:
        raise ValueError(f"No weighted-average price stored for year {year}.")
    return float(price)


# --- Generic mathematical helper tools (forcing multi-hop reasoning) ---------

def add_numbers(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*. Simple on purpose."""
    return a + b


def multiply_numbers(a: float, b: float) -> float:
    """Return the product of *a* and *b*."""
    return a * b


def convert_dollars_to_millions(amount_usd: float) -> float:
    """Utility to express an amount in plain U.S. dollars as *millions* of dollars."""
    return amount_usd / 1_000_000


# --- Distractor / non-essential tools ---------------------------------------

def get_total_dividends_paid_in_year(year: int) -> float:
    """
    Return the total cash dividends (in millions USD) the company distributed to
    shareholders during *year*.  Not relevant for ESPP but provided to increase
    the tool surface.
    """
    divs = _select_one("SELECT total_dividends_mil FROM dividends WHERE year = ?;", (year,))
    if divs is None:
        raise ValueError(f"No dividend information for year {year}.")
    return float(divs)
