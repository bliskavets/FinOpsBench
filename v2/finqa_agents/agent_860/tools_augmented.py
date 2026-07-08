"""tools_augmented.py
A richer set of helper functions ("tools") that sit on top of the augmented
synthetic_finance.db created by synthetic_db_generator_augmented.py.  The
tools intentionally expose only high-level, task-oriented operations rather
than raw SQL so that an agent must chain several of them together to reach the
answer.
"""

from pathlib import Path
from typing import List, Tuple
import sqlite3

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tool functions — these are what a downstream agent can invoke.
# ---------------------------------------------------------------------------

def list_all_company_symbols() -> List[str]:
    """Return a list of all available company ticker symbols (e.g. ["SLB", "AAPL"])."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT symbol FROM companies ORDER BY symbol ASC;")
        return [row[0] for row in cur.fetchall()]


def get_company_name(symbol: str) -> str:
    """Given a ticker symbol, return the company’s full, human-readable name."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies WHERE symbol = ?;", (symbol,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown company symbol: {symbol}")
    return row[0]


def get_available_years_for_company(symbol: str) -> List[int]:
    """Return all calendar years for which share-repurchase data exist for *symbol*."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM share_repurchases
            WHERE company_id = (SELECT company_id FROM companies WHERE symbol = ?)
            ORDER BY year ASC;
            """,
            (symbol,),
        )
        return [row[0] for row in cur.fetchall()]


def get_average_repurchase_price(symbol: str, year: int) -> float:
    """Return the average price paid per share (USD) for *symbol* in *year*."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT avg_price_per_share FROM share_repurchases
            WHERE company_id = (SELECT company_id FROM companies WHERE symbol = ?)
              AND year = ?;
            """,
            (symbol, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No repurchase data for {symbol} in {year}")
    return float(row[0])


def compute_percentage_change(start_price: float, end_price: float) -> int:
    """Compute percent change from *start_price* to *end_price* and round to int."""
    if start_price == 0:
        raise ValueError("start_price cannot be zero for percentage computation")
    pct = (end_price - start_price) / start_price * 100.0
    return int(round(pct))

# ---------------------------------------------------------------------------
# Additional (potentially distracting) tools
# ---------------------------------------------------------------------------

def list_quarterly_dividends(symbol: str, year: int) -> List[float]:
    """Return the 4 quarterly dividend-per-share amounts for *symbol* in *year*.
    This information is *not* required to answer the target question but may be
    useful for other analyses.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT dividend_per_share FROM quarterly_dividends
            WHERE company_id = (SELECT company_id FROM companies WHERE symbol = ?)
              AND year = ?
            ORDER BY quarter ASC;
            """,
            (symbol, year),
        )
        return [row[0] for row in cur.fetchall()]


def get_year_with_highest_avg_price(symbol: str) -> Tuple[int, float]:
    """Return the (year, price) pair corresponding to the highest average
    repurchase price for *symbol* across all available years.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year, avg_price_per_share
            FROM share_repurchases
            WHERE company_id = (SELECT company_id FROM companies WHERE symbol = ?)
            ORDER BY avg_price_per_share DESC
            LIMIT 1;
            """,
            (symbol,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No repurchase data for {symbol}")
    return int(row[0]), float(row[1])
