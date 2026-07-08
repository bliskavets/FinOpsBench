import os
import sqlite3
from typing import List, Optional

"""
A richer, more distracting toolset for the *augmented* synthetic environment.
Only a subset of these helpers is strictly required to answer the UPS ROI
question, but additional utilities are exposed to increase the branching
factor for agentic exploration.

NOTE:  Direct SQL access is still **not** provided.  All interaction must go
through the narrowly scoped functions defined below.
"""

# ---------------------------------------------------------------------------
# Global DB location helper
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def set_db_path(path: str):
    """Override the default SQLite path (useful for unit-tests)."""
    global _DB_PATH
    _DB_PATH = path


# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[str]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_column(query: str, params: tuple) -> List[str]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------


def lookup_ticker_by_company_name(company_name: str) -> str:
    """Return the primary ticker for a given *exact* company name."""
    ticker = _fetch_single_value(
        "SELECT ticker FROM companies WHERE name = ?", (company_name,)
    )
    if ticker is None:
        raise ValueError(f"Company not found: {company_name}")
    return ticker


def get_last_trading_day_of_year(year: int) -> str:
    """Return ISO date (YYYY-MM-DD) of the final recorded trading day in `year`."""
    date_str = _fetch_single_value(
        "SELECT date FROM trading_days WHERE year = ? ORDER BY date DESC LIMIT 1",
        (year,),
    )
    if date_str is None:
        raise ValueError(f"No trading day found for year {year}")
    return date_str


def get_price_on(date: str, ticker: str) -> float:
    """Return closing price for `ticker` on a specific calendar `date`."""
    price = _fetch_single_value(
        """
        SELECT pr.close_price
        FROM prices   AS pr
        JOIN companies       AS c  ON c.id  = pr.company_id
        JOIN trading_days    AS td ON td.id = pr.trading_day_id
        WHERE c.ticker = ? AND td.date = ?
        """,
        (ticker, date),
    )
    if price is None:
        raise ValueError(f"Price not found for {ticker} on {date}")
    return float(price)


def get_year_end_price(ticker: str, year: int) -> float:
    """Convenience wrapper that fetches the closing price on the last trading day of `year`."""
    last_day = get_last_trading_day_of_year(year)
    return get_price_on(last_day, ticker)


def calculate_roi(purchase_price: float, sale_price: float, decimals: int = 1) -> str:
    """Return ROI percentage as a formatted string (e.g. "-8.9%")."""
    if purchase_price == 0:
        raise ZeroDivisionError("Purchase price cannot be zero when computing ROI.")
    pct = (sale_price - purchase_price) / purchase_price * 100
    return f"{pct:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Additional *distractor* tools — potentially useful for other tasks but
# irrelevant to the current ROI question.  They are included to enlarge the
# action-space and make reasoning paths less obvious.
# ---------------------------------------------------------------------------

def list_companies_in_sector(sector_name: str) -> List[str]:
    """Return tickers of all companies that belong to the specified sector."""
    return _fetch_column(
        """
        SELECT c.ticker
        FROM companies AS c
        JOIN sectors   AS s ON s.id = c.sector_id
        WHERE s.name = ?
        ORDER BY c.ticker
        """,
        (sector_name,),
    )


def get_total_dividends(ticker: str, start_year: int, end_year: int) -> float:
    """Return the cumulative dividends paid between the given years (inclusive)."""
    rows = _fetch_column(
        """
        SELECT d.amount
        FROM dividends AS d
        JOIN companies AS c ON c.id = d.company_id
        WHERE c.ticker = ? AND SUBSTR(d.ex_date, 1, 4) BETWEEN ? AND ?
        """,
        (ticker, str(start_year), str(end_year)),
    )
    return round(sum(float(r) for r in rows), 2)
