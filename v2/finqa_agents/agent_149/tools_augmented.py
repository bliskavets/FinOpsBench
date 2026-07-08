import sqlite3
from typing import List, Tuple, Dict

# Path to the database produced by `synthetic_db_generator_augmented.py`
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only query against the augmented synthetic DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def list_all_investment_names() -> List[str]:
    """Return every investment name that exists in the database (sorted)."""
    rows = _run_query(
        "SELECT name FROM investments ORDER BY name;"
    )
    return [r[0] for r in rows]


def get_ticker_for_investment(investment_name: str) -> str:
    """Given the official investment name, return its ticker symbol."""
    rows = _run_query(
        """
        SELECT ticker FROM investments WHERE name = ?;
        """,
        (investment_name,),
    )
    if not rows:
        raise ValueError(f"Unknown investment name: {investment_name}")
    return rows[0][0]


def get_price_for_ticker_on_date(ticker: str, date: str) -> float:
    """Return the recorded closing price for the given ticker on the specified date (YYYY-MM-DD)."""
    rows = _run_query(
        """
        SELECT p.price
        FROM prices AS p
        JOIN investments AS i ON i.id = p.investment_id
        WHERE i.ticker = ? AND p.date = ?;
        """,
        (ticker, date),
    )
    if not rows:
        raise ValueError(f"No price found for ticker {ticker} on {date}")
    return rows[0][0]


def calculate_percentage_return(start_price: float, end_price: float) -> float:
    """Compute the simple percentage return between two prices.
    Example: 100 -> 162 returns 62.0 (not formatted)."""
    if start_price == 0:
        raise ZeroDivisionError("Start price cannot be zero")
    return (end_price - start_price) / start_price * 100.0

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def get_investments_by_category(category: str) -> List[str]:
    """Return all investment names that belong to a given category (case-insensitive)."""
    rows = _run_query(
        """
        SELECT name FROM investments WHERE LOWER(category) = LOWER(?) ORDER BY name;
        """,
        (category,),
    )
    return [r[0] for r in rows]


def search_investments(keyword: str) -> List[str]:
    """Fuzzy search for investments whose *name* or *ticker* contains the given keyword.
    Useful when the exact name is unknown."""
    like_kw = f"%{keyword}%"
    rows = _run_query(
        """
        SELECT name FROM investments
        WHERE name LIKE ? OR ticker LIKE ?
        ORDER BY name;
        """,
        (like_kw, like_kw),
    )
    return [r[0] for r in rows]


def get_average_dividend(investment_name: str, start_date: str, end_date: str) -> float:
    """Return the average dividend amount between the two dates (inclusive).
    This information is *not* necessary for the main question but could be
    helpful for other analyses."""
    rows = _run_query(
        """
        SELECT AVG(d.dividend)
        FROM dividends AS d
        JOIN investments AS i ON i.id = d.investment_id
        WHERE i.name = ? AND d.ex_date BETWEEN ? AND ?;
        """,
        (investment_name, start_date, end_date),
    )
    avg_val = rows[0][0]
    if avg_val is None:
        raise ValueError("No dividend data found for the requested period")
    return avg_val
