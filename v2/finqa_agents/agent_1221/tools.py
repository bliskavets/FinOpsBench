import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# tools.py  –  high-level helper functions that an agent can invoke.
# ---------------------------------------------------------------------------
# The tools hide all low-level SQL details and expose human-readable actions
# such that an agent can compose them to solve the task.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple) -> Optional[int]:
    """Utility: run a query that is expected to return a single integer."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_monthly_shares_purchased(month_year: str) -> int:
    """Return the number of shares the company repurchased in a given month.

    The *month_year* argument must look like "october 2010", "november 2010",
    etc.  The match is case-insensitive and ignores leading/trailing spaces.
    """
    shares = _fetch_one(
        """
        SELECT shares_purchased
        FROM   repurchase_stats
        WHERE  lower(trim(period)) = lower(trim(?))
        AND    period_type = 'monthly'
        """,
        (month_year,),
    )
    if shares is None:
        raise ValueError(f"No monthly data found for period '{month_year}'.")
    return shares


def get_quarterly_total_shares(quarter: str, year: int) -> int:
    """Return the total number of shares repurchased in a given quarter.

    Example: quarter="fourth", year=2010.
    The function looks for a period description that contains both the given
    quarter label and the year.  It expects exactly one match.
    """
    period_pattern = f"total {quarter.strip()} quarter {year}"
    shares = _fetch_one(
        """
        SELECT shares_purchased
        FROM   repurchase_stats
        WHERE  lower(period) = lower(?)
        AND    period_type = 'quarterly'
        """,
        (period_pattern,),
    )
    if shares is None:
        raise ValueError(
            f"Could not find quarterly total for '{quarter} {year}'.")
    return shares


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return *part / whole* as a percentage string rounded to *decimals*.

    Example: calculate_percentage(5, 20, 1) -> "25.0%".
    """
    if whole == 0:
        raise ZeroDivisionError("Argument 'whole' must not be zero.")
    pct = round(part / whole * 100, decimals)
    # Ensure the desired number of decimal places is preserved when formatting
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(pct)
