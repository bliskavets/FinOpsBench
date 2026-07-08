import sqlite3
from pathlib import Path
from typing import List, Optional

"""
Tools on top of the *augmented* synthetic financial database (synthetic_finance.db).

The schema (see `synthetic_db_generator_augmented.py`) contains several tables that
model quarterly share-repurchase activity with additional noise.  These helper
functions purposefully expose only higher-level abstractions – the agent cannot
issue free-form SQL but must chain the provided tools.

The set below is designed so that the correct answer can be reached through a
multi-hop reasoning path:

1. get_quarter_id  -> discover the surrogate key for Q4-2016
2. list_periods_in_quarter -> introspect available monthly (period) labels
3. get_period_id   -> obtain the surrogate key for the December row
4. get_shares_purchased -> fetch the raw share count for that period
5. get_total_shares_in_quarter -> fetch the total quarter amount
6. calculate_percentage -> transform the two integers into a percentage string

A few *distractor* tools (e.g. stock-price retrieval) are provided to increase
solution space complexity but are not required for the target question.
"""

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None):
    """Open a read-only SQLite connection (foreign keys enforced)."""
    path = db_path or DB_PATH
    uri = f"file:{path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# ---------------------------------------------------------------------------
# Core tools – sufficient to compute the answer
# ---------------------------------------------------------------------------

def get_quarter_id(year: int, quarter: int) -> int:
    """Return the primary-key ID for the requested *year* and *quarter*.

    Raises ValueError if the quarter does not exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM quarters
            WHERE year = ? AND quarter = ?
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Quarter Q{quarter}-{year} not found in DB.")
        return row[0]


def list_periods_in_quarter(quarter_id: int) -> List[str]:
    """Return the *label* values for each period associated with *quarter_id*.

    Example result for Q4-2016:
        ["Oct. 1 through Oct. 31", "Nov. 1 through Nov. 30",
         "Dec. 1 through Dec. 31", "Total"]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT label
            FROM periods
            WHERE quarter_id = ?
            ORDER BY id
            """,
            (quarter_id,),
        )
        return [r[0] for r in cur.fetchall()]


def get_period_id(quarter_id: int, month_abbr: str) -> int:
    """Return the period.id for the given *month_abbr* within *quarter_id*.

    Special case: month_abbr may be "Tot" (for the total row).
    """
    month_abbr = month_abbr.strip().title()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM periods
            WHERE quarter_id = ? AND month_abbr = ?
            """,
            (quarter_id, month_abbr),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No period with month_abbr '{month_abbr}' in quarter_id={quarter_id}."
            )
        return row[0]


def get_shares_purchased(period_id: int) -> int:
    """Return the *shares_purchased* figure for a specific period row."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_purchased
            FROM share_repurchases
            WHERE period_id = ?
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No share-repurchase record for period_id={period_id}.")
        return row[0]


def get_total_shares_in_quarter(quarter_id: int) -> int:
    """Return the total number of shares purchased during the entire quarter.

    Implementation looks for the period with month_abbr == "Tot".  If that row
    is missing we fall back to summing the individual months.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        # Preferred path: use the explicit total row
        cur.execute(
            """
            SELECT sr.shares_purchased
            FROM periods AS p
            JOIN share_repurchases AS sr ON sr.period_id = p.id
            WHERE p.quarter_id = ? AND p.month_abbr = 'Tot'
            """,
            (quarter_id,),
        )
        row = cur.fetchone()
        if row is not None:
            return row[0]
        # Fallback path – sum over months
        cur.execute(
            """
            SELECT SUM(sr.shares_purchased)
            FROM periods AS p
            JOIN share_repurchases AS sr ON sr.period_id = p.id
            WHERE p.quarter_id = ? AND p.month_abbr != 'Tot'
            """,
            (quarter_id,),
        )
        total = cur.fetchone()[0]
        return total


def calculate_percentage(part: int, whole: int, rounded: bool = True) -> str:
    """Return *part* expressed as a percentage of *whole*.

    If *rounded* is True (default) the value is rounded to the nearest integer
    and suffixed with "%" (e.g., "34%").  Otherwise two-decimal precision is
    used (e.g., "33.99%").
    """
    if whole == 0:
        raise ValueError("'whole' must not be zero for percentage calculation.")
    pct = part / whole * 100
    return f"{round(pct) if rounded else pct:.2f}%" if not rounded else f"{round(pct)}%"

# ---------------------------------------------------------------------------
# Distractor / supplemental tools (not needed for the answer, but plausible)
# ---------------------------------------------------------------------------

def get_stock_price_on(iso_date: str) -> float:
    """Return the closing stock price on *iso_date* (YYYY-MM-DD).

    This information is irrelevant for the target question but might tempt an
    incautious agent into unnecessary calls.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT close_price FROM stock_prices WHERE trade_date = ?;",
            (iso_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No stock-price record for date {iso_date}.")
        return row[0]


def get_average_price_for_period(period_id: int) -> Optional[float]:
    """Return the *average_price* for share repurchases in the given period."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT average_price
            FROM share_repurchases
            WHERE period_id = ?
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No repurchase data for period_id={period_id}.")
        return row[0]