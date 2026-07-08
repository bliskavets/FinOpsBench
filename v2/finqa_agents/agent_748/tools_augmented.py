import sqlite3
from typing import List, Optional

"""
Tools (augmented layer)
=======================
These helpers are **the only surface** an autonomous agent can use to interact
with the underlying SQLite database produced by `synthetic_db_generator_augmented.py`.

Design principles
-----------------
1.  Force multi-hop retrieval: the agent must chain several calls in order to
    reach the facts that matter for the final calculation (low price Q4-2004 →
    closing price 2005-03-18).
2.  Introduce light noise: some functions expose information that looks useful
    but is actually irrelevant for the specific question, which should make the
    reasoning space broader and harder.
3.  Keep each tool **pure** and side-effect-free (a brand-new DB connection is
    opened for every call) so that the evaluation harness can replay tool calls
    deterministically.
"""

_DB_PATH = "synthetic_finance.db"  # default location – may be overridden via kwarg


# ---------------------------------------------------------------------------
#  Low-level DB connection helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _conn(db_path: Optional[str] = None):
    """Return a fresh SQLite connection to the finance DB."""
    return sqlite3.connect(db_path or _DB_PATH)


# ---------------------------------------------------------------------------
#  COMPANY-LEVEL TOOLS
# ---------------------------------------------------------------------------

def list_company_tickers(db_path: Optional[str] = None) -> List[str]:
    """Return the list of all available tickers (useful to discover the universe)."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT ticker FROM company ORDER BY ticker")
        return [row[0] for row in cur.fetchall()]


def get_company_id_by_ticker(ticker: str, db_path: Optional[str] = None) -> int:
    """Map a ticker symbol (e.g. 'REG') to its internal company id."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM company WHERE ticker = ?", (ticker,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown ticker: {ticker}")
        return row[0]


# ---------------------------------------------------------------------------
#  QUARTER-LEVEL TOOLS (two-hop access on purpose)
# ---------------------------------------------------------------------------

def get_quarter_id(company_id: int, fiscal_year: int, quarter_no: int, *, db_path: Optional[str] = None) -> int:
    """Return the row id for a given company/year/quarter combo."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM quarter
            WHERE company_id = ? AND fiscal_year = ? AND quarter_no = ?
            """,
            (company_id, fiscal_year, quarter_no),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Quarter not found (company=%s, year=%s, q=%s)" % (company_id, fiscal_year, quarter_no))
        return row[0]


def get_price_stat(quarter_id: int, stat_type: str, *, db_path: Optional[str] = None) -> float:
    """Fetch a statistic ('high', 'low', 'avg', …) for a given quarter id."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT price FROM price_stat WHERE quarter_id = ? AND stat_type = ?",
            (quarter_id, stat_type.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Statistic {stat_type} not found for quarter_id {quarter_id}")
        return float(row[0])


# ---------------------------------------------------------------------------
#  DAILY PRICE TOOLS (again, two hops)
# ---------------------------------------------------------------------------

def get_trading_day_id(company_id: int, trade_date: str, *, db_path: Optional[str] = None) -> int:
    """Return the trading_day row id for a company/date pair."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM trading_day WHERE company_id = ? AND trade_date = ?",
            (company_id, trade_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No trading day for company {company_id} on {trade_date}")
        return row[0]


def get_trading_day_price(trading_day_id: int, price_type: str, *, db_path: Optional[str] = None) -> float:
    """Retrieve a price (open/close/high/low) for a specific trading_day id."""
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT price FROM trading_day_price WHERE trading_day_id = ? AND price_type = ?",
            (trading_day_id, price_type.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Price type {price_type} not found for trading_day_id {trading_day_id}"
            )
        return float(row[0])


# ---------------------------------------------------------------------------
#  UTILITY TOOLS (math, conversions, misc.)
# ---------------------------------------------------------------------------

def quarter_name_to_number(name: str) -> int:
    """Convert common textual quarter names to their numeric form.

    Examples
    --------
    >>> quarter_name_to_number('Q4')
    4
    >>> quarter_name_to_number('fourth')
    4
    >>> quarter_name_to_number('quarter ended december 31')
    4
    """
    name = name.lower().strip()
    mapping = {
        "q1": 1,
        "first": 1,
        "q2": 2,
        "second": 2,
        "q3": 3,
        "third": 3,
        "q4": 4,
        "fourth": 4,
        "quarter ended march 31": 1,
        "quarter ended june 30": 2,
        "quarter ended september 30": 3,
        "quarter ended december 31": 4,
    }
    if name not in mapping:
        raise ValueError(f"Unsupported quarter name: {name}")
    return mapping[name]


def percentage_change(start_price: float, end_price: float) -> float:
    """Compute percentage change (rounded to one decimal place)."""
    if start_price == 0:
        raise ZeroDivisionError("start_price cannot be zero")
    return round((end_price - start_price) / start_price * 100, 1)


# ---------------------------------------------------------------------------
#  DISTRACTOR / NOISE TOOLS (provide irrelevant info to mislead naïve agents)
# ---------------------------------------------------------------------------

def get_random_daily_close(company_ticker: str, *, db_path: Optional[str] = None) -> float:
    """Return a *random* closing price for the given company in 2005.

    This is **not** required for the main reasoning chain but could appear
    attractive to an agent that fails to read the question carefully.
    """
    import random

    comp_id = get_company_id_by_ticker(company_ticker, db_path=db_path)
    with _conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tdp.price
            FROM trading_day td
            JOIN trading_day_price tdp ON tdp.trading_day_id = td.id
            WHERE td.company_id = ? AND substr(td.trade_date,1,4) = '2005' AND tdp.price_type = 'close'
            """,
            (comp_id,),
        )
        prices = [row[0] for row in cur.fetchall()]
        if not prices:
            raise ValueError("No 2005 closing prices for ticker %s" % company_ticker)
        return float(random.choice(prices))
