import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> float:
    """Low-level helper that fetches exactly one cell (first row/first col).
    Raises if nothing is returned so that upstream tool can surface a clear error.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database")
    return float(row[0])


# ---------------------------------------------------------------------------
# Finance-centric tools that expose *abstract* queries (no raw SQL for agents)
# ---------------------------------------------------------------------------

def fetch_yearly_beginning_balance(year: int) -> float:
    """Return the number of shares (in millions) that were outstanding at the
    very beginning of the specified calendar year. Data come from the
    yearly_share_stats helper table in the synthetic database.
    """
    sql = (
        "SELECT beginning_balance FROM yearly_share_stats "
        "WHERE year = ?"
    )
    return _query_single_value(sql, (year,))


def fetch_yearly_ending_balance(year: int) -> float:
    """Return the number of shares (in millions) that were outstanding at the
    very end (December-31) of the specified calendar year.
    """
    sql = (
        "SELECT ending_balance FROM yearly_share_stats "
        "WHERE year = ?"
    )
    return _query_single_value(sql, (year,))


def fetch_month_end_balance(year: int, month: int) -> float:
    """Return shares outstanding (in millions) on the last calendar day of the
    requested month.
    This tool is a lower-level alternative and is **not** required for the
    shortest correct path, but it introduces another possible route the agent
    could choose.
    """
    # Build ISO date for the last day of month. We rely on SQLite's
    # strftime trick; it is simpler than reproducing calendrical logic here.
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    iso_mask = f"{year:04d}-{month:02d}-%"  # match any day inside the month
    cur.execute(
        """
        SELECT date, shares_outstanding
        FROM share_balances
        WHERE date LIKE ?
        ORDER BY date DESC
        LIMIT 1;
        """,
        (iso_mask,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Month-end balance not found in DB (probably outside range)")
    return float(row[1])


# ---------------------------------------------------------------------------
# Generic arithmetic helpers – encourage multi-hop reasoning
# ---------------------------------------------------------------------------

def add_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    if not values:
        raise ValueError("add_numbers received an empty list")
    return sum(values)


def divide(value: float, divisor: float) -> float:
    """Divide *value* by *divisor* and return the quotient as float.
    A dedicated divide helper makes it impossible to compute an average in a
    single call, forcing the agent to chain at least two math tools together.
    """
    if divisor == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return value / divisor


# ---------------------------------------------------------------------------
# Distractor tools (not needed for the correct answer but plausible)
# ---------------------------------------------------------------------------

def get_closing_price(iso_date: str) -> float:
    """Return the (synthetic) closing share price for the provided trading day.
    This data live in the *trading_days* table and are totally irrelevant to
    the number-of-shares question, but could lure less-capable agents down an
    unhelpful path.
    """
    return _query_single_value(
        "SELECT close_price FROM trading_days WHERE date = ?",
        (iso_date,),
    )
