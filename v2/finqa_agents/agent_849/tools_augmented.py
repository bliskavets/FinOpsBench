import sqlite3
from pathlib import Path
from statistics import mean
from typing import List, Dict

"""
A richer tools palette built on top of the *augmented* synthetic database.
The API purposefully offers multiple overlapping or partially-useful helpers so
that an agent must decide which calls are actually relevant to the problem at
hand.

Core concept the agent ultimately needs:
  * yearly_total_returns table → total_return_factor per (ticker, year)
With these yearly factors one can reconstruct the cumulative growth factor for
any multi-year horizon by multiplying the factors together.

The agent will also find extra utilities that look tempting but are *not*
required – e.g. daily prices – thereby increasing the search space.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    """Return a new SQLite connection to the synthetic database."""
    return sqlite3.connect(str(_DB_PATH), isolation_level=None)

###############################################################################
# Public tool functions (exposed to the agent)                                #
###############################################################################


def list_all_tickers() -> List[str]:
    """Return every ticker symbol that exists in the database (sorted)."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT ticker FROM stocks ORDER BY ticker;")
        return [row[0] for row in cur.fetchall()]


def get_stock_full_name(ticker: str) -> str:
    """Given a ticker, return its descriptive full name."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM stocks WHERE ticker = ?;", (ticker,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown ticker: {ticker}")
        return row[0]


def list_years_available(ticker: str) -> List[int]:
    """List calendar years for which yearly total-return factors are recorded."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
              FROM yearly_total_returns ytr
              JOIN stocks s ON s.stock_id = ytr.stock_id
             WHERE s.ticker = ?
             ORDER BY year;
            """,
            (ticker,),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_yearly_total_return_factor(ticker: str, year: int) -> float:
    """Return the total-return factor (1 + r) for `ticker` in a given `year`."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ytr.total_return_factor
              FROM yearly_total_returns ytr
              JOIN stocks s ON s.stock_id = ytr.stock_id
             WHERE s.ticker = ? AND ytr.year = ?;
            """,
            (ticker, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No yearly total-return factor for ticker {ticker} in {year}."
            )
        return float(row[0])


def get_yearly_total_return_factors(ticker: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping {year: factor} for the inclusive range [start_year, end_year]."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ytr.year, ytr.total_return_factor
              FROM yearly_total_returns ytr
              JOIN stocks s ON s.stock_id = ytr.stock_id
             WHERE s.ticker = ? AND ytr.year BETWEEN ? AND ?
             ORDER BY ytr.year;
            """,
            (ticker, start_year, end_year),
        )
        data = {int(year): float(factor) for year, factor in cur.fetchall()}
        if len(data) != (end_year - start_year + 1):
            missing = {y for y in range(start_year, end_year + 1) if y not in data}
            raise ValueError(
                f"Missing yearly factors for {ticker} years: {sorted(missing)}"
            )
        return data


# --------------------------------------------------------------------------- #
#  Convenience mathematics tools                                              #
# --------------------------------------------------------------------------- #

def multiply_factors(factors: List[float]) -> float:
    """Return the cumulative product of a list of numeric factors."""
    prod = 1.0
    for f in factors:
        prod *= f
    return prod

# --------------------------------------------------------------------------- #
#  Distraction / supplementary tools                                          #
# --------------------------------------------------------------------------- #

def sample_daily_prices(ticker: str, year: int, n: int = 5) -> List[float]:
    """
    Return up to `n` adjusted-close prices chosen at random from `daily_prices`
    for the specified `ticker` and `year`.

    This information is NOT necessary for answering the performance question,
    but may appear enticing to a naive agent.
    """
    import random  # local import to keep dependency surface minimal

    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT dp.adj_close
              FROM daily_prices dp
              JOIN stocks s ON s.stock_id = dp.stock_id
             WHERE s.ticker = ? AND dp.date LIKE ? || '%';
            """,
            (ticker, f"{year:04d}"),
        )
        prices = [float(r[0]) for r in cur.fetchall()]
        random.shuffle(prices)
        return prices[:n]


def average_daily_price(ticker: str, year: int) -> float:
    """Return the mean adjusted-close price for `ticker` across the given year."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT AVG(adj_close)
              FROM daily_prices dp
              JOIN stocks s ON s.stock_id = dp.stock_id
             WHERE s.ticker = ? AND dp.date LIKE ? || '%';
            """,
            (ticker, f"{year:04d}"),
        )
        (avg_val,) = cur.fetchone()
        if avg_val is None:
            raise ValueError(f"No daily prices for {ticker} in {year}")
        return float(avg_val)