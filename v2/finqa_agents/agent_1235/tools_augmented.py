import sqlite3
from typing import List, Tuple, Optional

"""
A richer set of domain-oriented helper functions ("tools") that wrap SQL
access to the augmented synthetic_finance.db.  These abstractions are the
only gateway an agent is allowed to use in order to reason about reserves,
commodity prices, royalty regimes, etc.  No raw SQL access is exposed.

The goal is to force the agent to combine several of these helpers (and pick
the relevant ones out of a larger set) to finally derive the requested
figure.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level private helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[Tuple]:
    """Utility to execute a query that should yield a single row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[Tuple]:
    """Utility to execute a query that can return many rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Primary reserve-related tools (useful for solving the task)
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return every fiscal year for which any reserve data exists."""
    rows = _fetch_all("SELECT fiscal_year FROM years ORDER BY fiscal_year", ())
    return [r[0] for r in rows]


def get_reserve_categories_for_year(year: int) -> List[str]:
    """
    Given a fiscal year, return all reserve change category codes that have an
    entry in the reserve_changes fact table for that year.
    """
    rows = _fetch_all(
        """
        SELECT rc.category_code
        FROM reserve_categories rc
        JOIN reserve_changes rch ON rch.category_id = rc.id
        JOIN years y ON y.id = rch.year_id
        WHERE y.fiscal_year = ?
        ORDER BY rc.category_code
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_reserve_amount(year: int, category_code: str) -> float:
    """
    Return the numeric amount (in the stored unit – million barrels) for the
    requested year & reserve category.  Raises ValueError if nothing exists.
    """
    row = _fetch_one(
        """
        SELECT rch.amount
        FROM reserve_changes rch
        JOIN reserve_categories rc  ON rc.id = rch.category_id
        JOIN years y               ON y.id  = rch.year_id
        WHERE y.fiscal_year = ? AND rc.category_code = ?
        """,
        (year, category_code),
    )
    if row is None:
        raise ValueError(f"No data for year={year}, category='{category_code}'.")
    return float(row[0])


def percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return a formatted percentage string rounded to the requested decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be 0 when computing a percentage.")
    value = (numerator / denominator) * 100
    fmt = "{:." + str(decimals) + "f}%"
    return fmt.format(round(value, decimals))

# ---------------------------------------------------------------------------
# Additional (distractor) tools – present to increase search space
# ---------------------------------------------------------------------------

def get_average_commodity_price(commodity: str, start_date: str, end_date: str) -> float:
    """
    Return the arithmetic average price (USD/bbl) for a commodity (e.g., "WTI")
    between the provided ISO dates (inclusive).  Irrelevant for the main task
    but can mislead an uninformed agent.
    """
    rows = _fetch_all(
        """
        SELECT AVG(price_usd_per_bbl)
        FROM commodity_prices
        WHERE commodity = ? AND price_date BETWEEN ? AND ?
        """,
        (commodity, start_date, end_date),
    )
    return float(rows[0][0]) if rows and rows[0][0] is not None else float('nan')


def get_royalty_bracket_for_price(oil_price_usd: float) -> Tuple[float, float]:
    """
    Given a hypothetical WTI price, return the (min_rate, max_rate) royalty
    bracket from the royalty_regimes table whose regime would apply (the last
    regime chronologically prior to today).  Again, not necessary for solving
    the reserve percentage calculation.
    """
    rows = _fetch_all(
        """
        SELECT min_rate, max_rate
        FROM royalty_regimes
        ORDER BY effective_from DESC
        LIMIT 1
        """,
        (),
    )
    if not rows:
        raise RuntimeError("No royalty regime configured in DB.")
    return tuple(rows[0])


def get_total_production_for_year(year: int) -> float:
    """
    Convenience wrapper that returns the (negative) production figure for the
    given year.  Production is negative by convention in the table.
    """
    return get_reserve_amount(year, "production")
