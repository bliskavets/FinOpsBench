import sqlite3
from datetime import datetime
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------
# Helper utilities (NOT exposed as tools – internal use only)
# ---------------------------------------------------------------

def _iso(date_like: str) -> str:
    """Return an ISO‐8601 date string (YYYY-MM-DD).

    The function accepts either an already‐ISO string or a shorthand like
    "mm/dd/yy" and normalises it.  It is mainly here so that an agent can call
    the high-level tool with either format and still succeed.
    """
    date_like = date_like.strip()
    # Fast path: already ISO
    if "-" in date_like:
        return date_like  # assume caller passed a correct ISO string

    month, day, year = date_like.split("/")
    if len(year) == 2:  # convert 05 → 2005
        year = "20" + year
    return f"{year}-{int(month):02d}-{int(day):02d}"


# ---------------------------------------------------------------
# Public tool functions (visible to the agent)
# ---------------------------------------------------------------

def get_repurchases_between(start_date: str, end_date: str) -> List[Dict]:
    """Return stock-repurchase entries that fall entirely within the date range.

    Parameters
    ----------
    start_date : str
        Inclusive lower bound of the period.  Accepts either ISO (YYYY-MM-DD)
        or US (MM/DD/YY) formats.
    end_date : str
        Inclusive upper bound of the period.  Same formatting rules as above.

    Returns
    -------
    List[Dict]
        Each element contains:
            {
              "shares_purchased": int,
              "average_price_per_share": float
            }
    """
    start_iso = _iso(start_date)
    end_iso = _iso(end_date)

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_purchased, average_price_per_share
            FROM stock_repurchases
            WHERE period_start >= ? AND period_end <= ?
            """,
            (start_iso, end_iso),
        )
        rows = cur.fetchall()

    return [
        {
            "shares_purchased": int(r[0]),
            "average_price_per_share": float(r[1]),
        }
        for r in rows
    ]


def compute_cash_used(shares: int, average_price: float) -> float:
    """Calculate the cash (in plain dollars) required for a repurchase lot."""
    return shares * average_price


def dollars_to_millions(amount: float, ndigits: int = 1) -> float:
    """Convert *amount* from dollars to millions and round to *ndigits* decimals."""
    return round(amount / 1_000_000, ndigits)


def sum_amounts(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric amounts."""
    return sum(amounts)
